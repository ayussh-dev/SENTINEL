"""
Risk & Evidence Intelligence Engine
Aggregates evidence from all modules with uncertainty quantification.
"""
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from uuid import UUID

from app.core.database import get_db
from app.models.analysis import AnalysisResult as AnalysisResultModel
from app.models.case import Case
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession


class RiskEngine:
    """Risk and evidence aggregation engine."""

    # Evidence category weights (configurable)
    DEFAULT_WEIGHTS = {
        "model_predictions": 0.35,
        "threat_intel": 0.25,
        "graph_relationships": 0.20,
        "behavioral_anomalies": 0.15,
        "analyst_feedback": 0.05,
    }

    # Risk level thresholds
    THRESHOLDS = {
        "critical": 80,
        "high": 60,
        "medium": 40,
        "low": 20,
    }

    def __init__(self, weights: Optional[Dict[str, float]] = None):
        self.weights = weights or self.DEFAULT_WEIGHTS
        # Normalize weights
        total = sum(self.weights.values())
        self.weights = {k: v / total for k, v in self.weights.items()}

    async def assess_case(self, case_id: UUID) -> Dict[str, Any]:
        """Assess risk for a case by aggregating all evidence."""
        async with get_db() as db:
            case = await db.get(Case, case_id)
            if not case:
                raise ValueError(f"Case {case_id} not found")

            # Get all evidence for the case
            result = await db.execute(
                select(AnalysisResultModel)
                .join(AnalysisResultModel.evidence)
                .where(AnalysisResultModel.evidence.has(case_id=case_id))
            )
            analyses = result.scalars().all()

            if not analyses:
                return self._empty_assessment()

            # Aggregate by category
            category_scores = self._aggregate_by_category(analyses)

            # Calculate weighted risk score
            risk_score = self._calculate_weighted_score(category_scores)

            # Determine risk level
            risk_level = self._determine_risk_level(risk_score)

            # Calculate uncertainty
            uncertainty = self._calculate_uncertainty(category_scores, analyses)

            # Evidence coverage
            evidence_coverage = self._calculate_coverage(analyses)

            # Build factor breakdown
            factors = self._build_factors(category_scores)

            # Last updated
            last_updated = max(a.analyzed_at for a in analyses) if analyses else datetime.now(timezone.utc)

            assessment = {
                "score": round(risk_score, 2),
                "level": risk_level,
                "factors": factors,
                "uncertainty": round(uncertainty, 4),
                "evidence_coverage": round(evidence_coverage, 4),
                "last_updated": last_updated.isoformat(),
                "total_analyses": len(analyses),
            }

            # Update case
            case.risk_score = round(risk_score, 2)
            case.risk_level = risk_level
            case.risk_assessment = assessment
            case.updated_at = datetime.now(timezone.utc)

            return assessment

    def _empty_assessment(self) -> Dict[str, Any]:
        return {
            "score": 0.0,
            "level": "informational",
            "factors": [],
            "uncertainty": 1.0,
            "evidence_coverage": 0.0,
            "last_updated": datetime.now(timezone.utc).isoformat(),
            "total_analyses": 0,
        }

    def _aggregate_by_category(self, analyses: List[AnalysisResultModel]) -> Dict[str, Dict[str, Any]]:
        """Aggregate analysis results by evidence category."""
        categories = {
            "model_predictions": {"scores": [], "confidences": [], "count": 0},
            "threat_intel": {"scores": [], "confidences": [], "count": 0},
            "graph_relationships": {"scores": [], "confidences": [], "count": 0},
            "behavioral_anomalies": {"scores": [], "confidences": [], "count": 0},
            "analyst_feedback": {"scores": [], "confidences": [], "count": 0},
        }

        for analysis in analyses:
            # Model predictions
            if analysis.module_name in ("url_engine", "message_engine", "transaction_engine"):
                risk_score = analysis.prediction.get("risk_score", 0)
                categories["model_predictions"]["scores"].append(risk_score)
                categories["model_predictions"]["confidences"].append(analysis.confidence)
                categories["model_predictions"]["count"] += 1

            # Threat intelligence matches
            for indicator in analysis.indicators:
                if indicator.get("type") == "threat_intel":
                    severity_map = {"critical": 90, "high": 70, "medium": 50, "low": 30}
                    score = severity_map.get(indicator.get("severity", "low"), 30)
                    confidence = indicator.get("confidence", 0.5)
                    categories["threat_intel"]["scores"].append(score)
                    categories["threat_intel"]["confidences"].append(confidence)
                    categories["threat_intel"]["count"] += 1

        return categories

    def _calculate_weighted_score(self, categories: Dict[str, Dict[str, Any]]) -> float:
        """Calculate weighted risk score from categories."""
        total_score = 0.0
        total_weight = 0.0

        for category, weight in self.weights.items():
            cat_data = categories.get(category, {})
            scores = cat_data.get("scores", [])

            if scores:
                # Use confidence-weighted average
                confidences = cat_data.get("confidences", [1.0] * len(scores))
                weighted_sum = sum(s * c for s, c in zip(scores, confidences))
                confidence_sum = sum(confidences)
                category_score = weighted_sum / confidence_sum if confidence_sum > 0 else 0
            else:
                category_score = 0

            total_score += category_score * weight
            total_weight += weight

        return total_score / total_weight if total_weight > 0 else 0

    def _determine_risk_level(self, risk_score: float) -> str:
        """Determine risk level from score."""
        for level, threshold in sorted(self.THRESHOLDS.items(), key=lambda x: -x[1]):
            if risk_score >= threshold:
                return level
        return "informational"

    def _calculate_uncertainty(
        self,
        categories: Dict[str, Dict[str, Any]],
        analyses: List[AnalysisResultModel]
    ) -> float:
        """Calculate uncertainty based on evidence quality and coverage."""
        # Factors that increase uncertainty
        uncertainty_factors = []

        # 1. Evidence coverage (0-1)
        evidence_coverage = len(analyses) / 10  # Normalize to ~10 analyses for full coverage
        evidence_coverage = min(evidence_coverage, 1.0)
        uncertainty_factors.append(1.0 - evidence_coverage)

        # 2. Confidence variance
        all_confidences = [a.confidence for a in analyses]
        if all_confidences:
            avg_conf = sum(all_confidences) / len(all_confidences)
            uncertainty_factors.append(1.0 - avg_conf)
        else:
            uncertainty_factors.append(1.0)

        # 3. Category completeness
        categories_with_data = sum(1 for c in categories.values() if c.get("count", 0) > 0)
        category_completeness = categories_with_data / len(self.weights)
        uncertainty_factors.append(1.0 - category_completeness)

        # 4. Score variance within categories
        for cat_data in categories.values():
            scores = cat_data.get("scores", [])
            if len(scores) > 1:
                mean_score = sum(scores) / len(scores)
                variance = sum((s - mean_score) ** 2 for s in scores) / len(scores)
                uncertainty_factors.append(min(variance / 1000, 0.5))  # Cap variance contribution

        # Average uncertainty
        return sum(uncertainty_factors) / len(uncertainty_factors) if uncertainty_factors else 1.0

    def _calculate_coverage(self, analyses: List[AnalysisResultModel]) -> float:
        """Calculate evidence coverage ratio."""
        # Expected modules: url_engine, message_engine, transaction_engine, graph_engine
        expected_modules = {"url_engine", "message_engine", "transaction_engine", "graph_engine"}
        covered_modules = {a.module_name for a in analyses}
        return len(covered_modules & expected_modules) / len(expected_modules)

    def _build_factors(self, categories: Dict[str, Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Build factor breakdown for explainability."""
        factors = []

        for category, weight in self.weights.items():
            cat_data = categories.get(category, {})
            scores = cat_data.get("scores", [])
            count = cat_data.get("count", 0)

            if scores:
                avg_score = sum(scores) / len(scores)
                contribution = avg_score * weight
            else:
                avg_score = 0
                contribution = 0

            factors.append({
                "category": category,
                "weight": weight,
                "score": round(avg_score, 2),
                "count": count,
                "contribution": round(contribution, 2),
            })

        # Sort by contribution descending
        factors.sort(key=lambda x: -x["contribution"])
        return factors

    async def get_risk_summary(self, case_id: UUID) -> Dict[str, Any]:
        """Get current risk assessment for a case."""
        async with get_db() as db:
            case = await db.get(Case, case_id)
            if not case:
                raise ValueError(f"Case {case_id} not found")

            if case.risk_assessment:
                return case.risk_assessment

            return await self.assess_case(case_id)

    def update_weights(self, new_weights: Dict[str, float]) -> None:
        """Update category weights."""
        self.weights = new_weights
        total = sum(self.weights.values())
        self.weights = {k: v / total for k, v in self.weights.items()}