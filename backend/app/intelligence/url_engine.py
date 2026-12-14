"""
URL Intelligence Engine
URL classification and reputation analysis.
"""
import time
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from urllib.parse import urlparse

from app.intelligence.base import (
    AnalysisRequest,
    AnalysisResult,
    GraphEntities,
    IntelligenceModule,
)


class URLEngine(IntelligenceModule):
    """URL classification and reputation analysis engine."""

    @property
    def module_name(self) -> str:
        return "url_engine"

    @property
    def supported_input_types(self) -> List[str]:
        return ["url"]

    async def analyze(self, request: AnalysisRequest) -> AnalysisResult:
        """Analyze URL for phishing/malicious indicators."""
        start_time = time.time()

        url = request.raw_input.get("url", "")
        if not url:
            raise ValueError("URL is required")

        # Extract features
        features = self._extract_features(url)

        # Threat intelligence lookup
        threat_intel_matches = await self._check_threat_intel(url)

        # Model prediction (placeholder - will be replaced with actual ML model)
        prediction, confidence = self._predict(features, threat_intel_matches)

        # Build indicators
        indicators = self._build_indicators(features, threat_intel_matches)

        # Build evidence
        evidence = self._build_evidence(features, threat_intel_matches)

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
        """Extract URL, domain, IP entities for graph."""
        url = request.raw_input.get("url", "")
        parsed = urlparse(url)

        entities = GraphEntities()

        # URL node
        entities.nodes.append({
            "type": "URL",
            "id": url,
            "properties": {
                "normalized_url": url,
                "original_url": url,
                "scheme": parsed.scheme,
                "domain": parsed.netloc,
                "path": parsed.path,
                "query": parsed.query,
                "risk_score": result.prediction.get("risk_score", 0),
            }
        })

        # Domain node
        if parsed.netloc:
            domain = parsed.netloc.lower()
            entities.nodes.append({
                "type": "Domain",
                "id": domain,
                "properties": {
                    "fqdn": domain,
                    "risk_score": result.prediction.get("risk_score", 0),
                }
            })
            # URL -> Domain relationship
            entities.relationships.append({
                "source": url,
                "target": domain,
                "type": "RESOLVES_TO",
                "properties": {"resolution_type": "A"}
            })

        return entities

    def get_model_info(self) -> Dict[str, Any]:
        return {
            "model_type": "xgboost",
            "version": "1.0.0",
            "features": ["lexical", "domain", "threat_intel"],
        }

    def _extract_features(self, url: str) -> Dict[str, Any]:
        """Extract lexical and domain features from URL."""
        parsed = urlparse(url)
        domain = parsed.netloc.lower()

        # Lexical features
        features = {
            "url_length": len(url),
            "domain_length": len(domain),
            "path_length": len(parsed.path),
            "query_length": len(parsed.query),
            "subdomain_count": len(domain.split(".")) - 2 if domain.count(".") > 1 else 0,
            "has_ip": self._is_ip(domain),
            "has_port": ":" in parsed.netloc and not parsed.netloc.endswith(":80") and not parsed.netloc.endswith(":443"),
            "scheme": parsed.scheme,
            "tld": domain.split(".")[-1] if "." in domain else "",
            "suspicious_tld": domain.split(".")[-1] in {"xyz", "tk", "ml", "ga", "cf", "top", "club", "work"},
            "entropy": self._calculate_entropy(url),
            "digit_ratio": sum(c.isdigit() for c in url) / len(url) if url else 0,
            "special_char_ratio": sum(not c.isalnum() for c in url) / len(url) if url else 0,
        }

        # Suspicious keywords
        suspicious_keywords = [
            "login", "signin", "verify", "update", "confirm", "secure",
            "account", "password", "credential", "bank", "paypal",
            "amazon", "microsoft", "apple", "google", "facebook"
        ]
        features["suspicious_keywords"] = [kw for kw in suspicious_keywords if kw in url.lower()]

        return features

    def _is_ip(self, domain: str) -> bool:
        """Check if domain is an IP address."""
        parts = domain.split(".")
        return len(parts) == 4 and all(p.isdigit() and 0 <= int(p) <= 255 for p in parts)

    def _calculate_entropy(self, s: str) -> float:
        """Calculate Shannon entropy of string."""
        from collections import Counter
        import math
        if not s:
            return 0.0
        counts = Counter(s)
        length = len(s)
        return -sum((count / length) * math.log2(count / length) for count in counts.values())

    async def _check_threat_intel(self, url: str) -> List[Dict[str, Any]]:
        """Check threat intelligence sources (placeholder)."""
        # TODO: Implement actual PhishTank, OpenPhish, URLhaus lookups
        return []

    def _predict(self, features: Dict[str, Any], threat_intel: List[Dict[str, Any]]) -> tuple:
        """Predict URL classification (placeholder - replace with ML model)."""
        # Simple rule-based for now
        risk_score = 0
        label = "benign"

        if features.get("has_ip"):
            risk_score += 30
        if features.get("suspicious_tld"):
            risk_score += 20
        if features.get("entropy", 0) > 4.0:
            risk_score += 15
        if len(features.get("suspicious_keywords", [])) > 2:
            risk_score += 20
        if threat_intel:
            risk_score += 50

        if risk_score >= 70:
            label = "malicious"
        elif risk_score >= 40:
            label = "suspicious"

        return {"label": label, "risk_score": min(risk_score, 100)}, min(risk_score / 100, 1.0)

    def _build_indicators(self, features: Dict[str, Any], threat_intel: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Build indicator list from features."""
        indicators = []

        if features.get("has_ip"):
            indicators.append({
                "type": "structural",
                "name": "ip_based_url",
                "value": True,
                "description": "URL uses IP address instead of domain",
                "severity": "high"
            })

        if features.get("suspicious_tld"):
            indicators.append({
                "type": "structural",
                "name": "suspicious_tld",
                "value": features.get("tld"),
                "description": f"High-risk TLD: .{features.get('tld')}",
                "severity": "medium"
            })

        if features.get("entropy", 0) > 4.0:
            indicators.append({
                "type": "lexical",
                "name": "high_entropy",
                "value": features.get("entropy"),
                "description": "High character entropy suggests algorithmic generation",
                "severity": "medium"
            })

        for kw in features.get("suspicious_keywords", []):
            indicators.append({
                "type": "lexical",
                "name": "suspicious_keyword",
                "value": kw,
                "description": f"Suspicious keyword found: {kw}",
                "severity": "low"
            })

        for match in threat_intel:
            indicators.append({
                "type": "threat_intel",
                "name": f"{match.get('source', 'unknown')}_match",
                "value": match.get("value"),
                "description": match.get("description", "Threat intelligence match"),
                "severity": "critical",
                "source": match.get("source"),
                "confidence": match.get("confidence")
            })

        return indicators

    def _build_evidence(self, features: Dict[str, Any], threat_intel: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Build supporting evidence."""
        evidence = [
            {
                "type": "feature_analysis",
                "source": "url_engine",
                "details": f"Extracted {len(features)} features from URL"
            }
        ]
        for match in threat_intel:
            evidence.append({
                "type": "threat_intel",
                "source": match.get("source"),
                "details": match.get("description")
            })
        return evidence