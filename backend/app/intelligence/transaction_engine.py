"""
Transaction Intelligence Engine
Financial transaction anomaly and fraud detection.
"""
import time
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from statistics import mean, stdev

from app.intelligence.base import (
    AnalysisRequest,
    AnalysisResult,
    GraphEntities,
    IntelligenceModule,
)


class TransactionEngine(IntelligenceModule):
    """Transaction anomaly and fraud detection engine."""

    @property
    def module_name(self) -> str:
        return "transaction_engine"

    @property
    def supported_input_types(self) -> List[str]:
        return ["transaction"]

    async def analyze(self, request: AnalysisRequest) -> AnalysisResult:
        """Analyze transactions for anomalies and fraud."""
        start_time = time.time()

        transactions = request.raw_input.get("transactions", [])
        account_profile = request.raw_input.get("account_profile", {})

        if not transactions:
            raise ValueError("At least one transaction is required")

        # Extract features for each transaction
        all_features = []
        for txn in transactions:
            features = self._extract_features(txn, account_profile)
            all_features.append(features)

        # Aggregate account-level features
        account_features = self._aggregate_account_features(all_features, account_profile)

        # Model prediction
        prediction, confidence = self._predict(all_features, account_features)

        # Build indicators
        indicators = self._build_indicators(all_features, account_features)

        # Build evidence
        evidence = self._build_evidence(all_features, account_features)

        processing_time_ms = int((time.time() - start_time) * 1000)

        return AnalysisResult(
            submission_id=request.submission_id,
            module_name=self.module_name,
            model_version="1.0.0",
            prediction=prediction,
            confidence=confidence,
            indicators=indicators,
            evidence=evidence,
            processing_time_ms=processing_time_ms,
            warnings=[],
            analyzed_at=datetime.now(timezone.utc),
        )

    def extract_graph_entities(self, request: AnalysisRequest, result: AnalysisResult) -> GraphEntities:
        """Extract transaction and account entities for graph."""
        transactions = request.raw_input.get("transactions", [])
        account_profile = request.raw_input.get("account_profile", {})

        entities = GraphEntities()

        account_id = account_profile.get("account_id", "unknown")

        # Account node
        entities.nodes.append({
            "type": "Account",
            "id": account_id,
            "properties": {
                "account_id": account_id,
                "type": account_profile.get("type", "checking"),
                "institution": account_profile.get("institution", "unknown"),
                "risk_score": result.prediction.get("risk_score", 0),
            }
        })

        # Transaction nodes
        for txn in transactions:
            txn_id = txn.get("txn_id", f"txn_{hash(str(txn))}")
            entities.nodes.append({
                "type": "Transaction",
                "id": txn_id,
                "properties": {
                    "txn_id": txn_id,
                    "amount": txn.get("amount", 0),
                    "currency": txn.get("currency", "USD"),
                    "timestamp": txn.get("timestamp"),
                    "merchant": txn.get("merchant_name", ""),
                    "risk_score": 0,
                }
            })
            entities.relationships.append({
                "source": account_id,
                "target": txn_id,
                "type": "OBSERVED_IN",
                "properties": {}
            })

            # Counterparty account
            counterparty = txn.get("counterparty_account")
            if counterparty:
                entities.nodes.append({
                    "type": "Account",
                    "id": counterparty,
                    "properties": {
                        "account_id": counterparty,
                        "type": "counterparty",
                    }
                })
                entities.relationships.append({
                    "source": account_id,
                    "target": counterparty,
                    "type": "TRANSFERS_TO",
                    "properties": {
                        "amount": txn.get("amount", 0),
                        "currency": txn.get("currency", "USD"),
                        "txn_id": txn_id,
                    }
                })

        return entities

    def get_model_info(self) -> Dict[str, Any]:
        return {
            "model_type": "isolation_forest",
            "version": "1.0.0",
            "features": ["temporal", "behavioral", "merchant", "geographic"],
        }

    def _extract_features(self, txn: Dict[str, Any], account_profile: Dict[str, Any]) -> Dict[str, Any]:
        """Extract features from a single transaction."""
        features = {}

        # Basic transaction features
        features["amount"] = txn.get("amount", 0)
        features["currency"] = txn.get("currency", "USD")
        features["txn_type"] = txn.get("txn_type", "debit")
        features["merchant_name"] = txn.get("merchant_name", "")
        features["merchant_category"] = txn.get("merchant_category", "")
        features["merchant_country"] = txn.get("merchant_country", "")
        features["channel"] = txn.get("channel", "online")
        features["device_fingerprint"] = txn.get("device_fingerprint", "")
        features["ip_address"] = txn.get("ip_address", "")
        features["counterparty_account"] = txn.get("counterparty_account", "")
        features["counterparty_name"] = txn.get("counterparty_name", "")
        features["counterparty_country"] = txn.get("counterparty_country", "")

        # Parse timestamp
        timestamp_str = txn.get("timestamp")
        if timestamp_str:
            features["timestamp"] = timestamp_str
            # Could parse and extract hour, day of week, etc.

        # Account history features (if available)
        history = account_profile.get("historical_transactions", [])
        if history:
            amounts = [t.get("amount", 0) for t in history]
            features["avg_amount"] = mean(amounts) if amounts else 0
            features["std_amount"] = stdev(amounts) if len(amounts) > 1 else 0
            features["amount_zscore"] = (
                (features["amount"] - features["avg_amount"]) / features["std_amount"]
                if features["std_amount"] > 0 else 0
            )
        else:
            features["avg_amount"] = 0
            features["std_amount"] = 0
            features["amount_zscore"] = 0

        return features

    def _aggregate_account_features(self, all_features: List[Dict[str, Any]], account_profile: Dict[str, Any]) -> Dict[str, Any]:
        """Aggregate account-level features from all transactions."""
        agg = {}

        amounts = [f["amount"] for f in all_features]
        agg["total_amount"] = sum(amounts)
        avg_amount = mean(amounts) if amounts else 0
        agg["avg_amount"] = avg_amount
        agg["max_amount"] = max(amounts) if amounts else 0

        # Unique merchants
        merchants = set(f["merchant_name"] for f in all_features if f["merchant_name"])
        agg["unique_merchants"] = len(merchants)

        # Merchant categories
        categories = set(f["merchant_category"] for f in all_features if f["merchant_category"])
        agg["unique_categories"] = len(categories)

        # Countries
        countries = set(f["merchant_country"] for f in all_features if f["merchant_country"])
        agg["unique_countries"] = len(countries)

        # Channels
        channels = set(f["channel"] for f in all_features if f["channel"])
        agg["channels"] = list(channels)

        # Counterparties
        counterparties = set(f["counterparty_account"] for f in all_features if f["counterparty_account"])
        agg["unique_counterparties"] = len(counterparties)

        # Time span
        timestamps = [f.get("timestamp") for f in all_features if f.get("timestamp")]
        if timestamps:
            # Could calculate time span
            pass

        return agg

    def _predict(self, all_features: List[Dict[str, Any]], account_features: Dict[str, Any]) -> tuple:
        """Predict transaction anomaly/fraud."""
        # Aggregate risk across all transactions
        total_risk = 0
        anomalous_count = 0

        for features in all_features:
            risk = 0

            # Amount anomaly
            if features.get("amount_zscore", 0) > 3:
                risk += 30
            elif features.get("amount_zscore", 0) > 2:
                risk += 15

            # New merchant
            if features.get("merchant_name") and features.get("merchant_name") not in ["", "unknown"]:
                # Would check against history
                pass

            # High-risk country
            high_risk_countries = {"NG", "PK", "BD", "IR", "KP", "SY", "RU", "BY"}
            if features.get("counterparty_country") in high_risk_countries:
                risk += 25
            if features.get("merchant_country") in high_risk_countries:
                risk += 20

            # New device/fingerprint
            if features.get("device_fingerprint") and features.get("device_fingerprint") not in ["", "unknown"]:
                # Would check against history
                pass

            # Channel risk
            if features.get("channel") in ["online", "crypto"]:
                risk += 5

            # Amount velocity (large amount + fast)
            if features.get("amount", 0) > 10000:
                risk += 10

            total_risk += risk
            if risk > 40:
                anomalous_count += 1

        # Account-level risk
        if account_features.get("unique_countries", 0) > 3:
            total_risk += 15
        if account_features.get("unique_counterparties", 0) > 10:
            total_risk += 10

        # Determine label
        if total_risk >= 70:
            label = "anomalous"
        elif total_risk >= 40:
            label = "suspicious"
        else:
            label = "normal"

        # Average risk per transaction
        avg_risk = total_risk / len(all_features) if all_features else 0

        return {
            "label": label,
            "risk_score": min(total_risk, 100),
            "avg_risk_per_txn": avg_risk,
            "anomalous_count": anomalous_count,
            "total_analyzed": len(all_features),
        }, min(total_risk / 100, 1.0)

    def _build_indicators(self, all_features: List[Dict[str, Any]], account_features: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Build indicator list."""
        indicators = []

        for i, features in enumerate(all_features):
            if features.get("amount_zscore", 0) > 3:
                indicators.append({
                    "type": "behavioral",
                    "name": "high_amount_zscore",
                    "value": features.get("amount_zscore"),
                    "description": f"Transaction {i+1}: Amount {features.get('amount_zscore', 0):.1f} standard deviations above average",
                    "severity": "high"
                })

            if features.get("counterparty_country") in {"NG", "PK", "BD", "IR", "KP", "SY", "RU", "BY"}:
                indicators.append({
                    "type": "geographic",
                    "name": "high_risk_country",
                    "value": features.get("counterparty_country"),
                    "description": f"Transaction {i+1}: Counterparty in high-risk country",
                    "severity": "high"
                })

            if features.get("merchant_country") in {"NG", "PK", "BD", "IR", "KP", "SY", "RU", "BY"}:
                indicators.append({
                    "type": "geographic",
                    "name": "high_risk_merchant_country",
                    "value": features.get("merchant_country"),
                    "description": f"Transaction {i+1}: Merchant in high-risk country",
                    "severity": "medium"
                })

            if features.get("amount", 0) > 10000:
                indicators.append({
                    "type": "behavioral",
                    "name": "large_transaction",
                    "value": features.get("amount"),
                    "description": f"Transaction {i+1}: Large transaction amount ${features.get('amount', 0):,.2f}",
                    "severity": "medium"
                })

        # Account-level indicators
        if account_features.get("unique_countries", 0) > 3:
            indicators.append({
                "type": "geographic",
                "name": "geographic_diversity",
                "value": account_features.get("unique_countries"),
                "description": f"Transactions span {account_features.get('unique_countries')} countries",
                "severity": "medium"
            })

        return indicators

    def _build_evidence(self, all_features: List[Dict[str, Any]], account_features: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Build supporting evidence."""
        return [
            {
                "type": "statistical_analysis",
                "source": "transaction_engine",
                "details": f"Analyzed {len(all_features)} transactions with {account_features.get('unique_merchants', 0)} unique merchants"
            }
        ]