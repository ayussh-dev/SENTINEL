"""
Maintenance Celery Tasks
Drift detection, retraining checks, cleanup, backups.
"""
import asyncio
from datetime import datetime, timezone, timedelta
from typing import Any, Dict, List, Optional

from celery import shared_task
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.config import settings
from app.models.model_registry import ModelVersion, PredictionLog, DriftReport
from app.models.audit import AuditEvent
from app.models.threat_intel import ThreatIndicator
from app.intelligence.risk_engine import RiskEngine


@shared_task(bind=True, max_retries=2, default_retry_delay=300)
def check_data_drift_task(self):
    """Check for data drift in model inputs."""
    return asyncio.run(_check_data_drift_async())


async def _check_data_drift_async() -> Dict[str, Any]:
    """Check for data drift across all production models."""
    async with get_db() as db:
        # Get all production models
        result = await db.execute(
            select(ModelVersion).where(ModelVersion.stage == "production")
        )
        models = result.scalars().all()

        if not models:
            return {"status": "completed", "message": "No production models to check"}

        drift_results = []

        for model in models:
            # Get reference data (training period)
            ref_end = model.evaluation_date or datetime.now(timezone.utc) - timedelta(days=30)
            ref_start = ref_end - timedelta(days=30)

            # Get current data (recent predictions)
            curr_end = datetime.now(timezone.utc)
            curr_start = curr_end - timedelta(days=7)

            # Get prediction logs for reference period
            ref_query = select(PredictionLog).where(
                PredictionLog.module_name == model.module_name,
                PredictionLog.model_version == model.version,
                PredictionLog.created_at >= ref_start,
                PredictionLog.created_at <= ref_end,
            )
            ref_result = await db.execute(ref_query)
            ref_logs = ref_result.scalars().all()

            # Get prediction logs for current period
            curr_query = select(PredictionLog).where(
                PredictionLog.module_name == model.module_name,
                PredictionLog.model_version == model.version,
                PredictionLog.created_at >= curr_start,
                PredictionLog.created_at <= curr_end,
            )
            curr_result = await db.execute(curr_query)
            curr_logs = curr_result.scalars().all()

            if not ref_logs or not curr_logs:
                continue

            # Extract features for drift detection
            ref_features = _extract_features(ref_logs)
            curr_features = _extract_features(curr_logs)

            # Compute drift for each feature
            for feature_name in ref_features:
                if feature_name not in curr_features:
                    continue

                ref_values = ref_features[feature_name]
                curr_values = curr_features[feature_name]

                # Population Stability Index (PSI)
                psi = _calculate_psi(ref_values, curr_values)

                # Kolmogorov-Smirnov test for numerical features
                ks_stat = _calculate_ks(ref_values, curr_values)

                # Determine if drift detected
                drift_detected = psi > 0.1 or ks_stat > 0.1

                drift_report = DriftReport(
                    module_name=model.module_name,
                    model_version=model.version,
                    drift_type="feature_drift",
                    feature_name=feature_name,
                    drift_score=psi,
                    threshold=0.1,
                    is_drift_detected=drift_detected,
                    reference_period_start=ref_start,
                    reference_period_end=ref_end,
                    current_period_start=curr_start,
                    current_period_end=datetime.now(timezone.utc),
                    details={
                        "psi": psi,
                        "ks_statistic": ks_stat,
                        "ref_count": len(ref_values),
                        "curr_count": len(curr_values),
                    },
                )

                # Save drift report
                async with get_db() as db:
                    db.add(drift_report)
                    await db.commit()

                drift_results.append({
                    "module": model.module_name,
                    "version": model.version,
                    "feature": feature_name,
                    "psi": psi,
                    "ks_statistic": ks_stat,
                    "drift_detected": drift_detected,
                })

        return {
            "status": "completed",
            "models_checked": len(models),
            "drift_results": drift_results,
        }


def _extract_features(logs: List[PredictionLog]) -> Dict[str, List[float]]:
    """Extract numerical features from prediction logs."""
    features = {}

    for log in logs:
        for key, value in log.input_features.items():
            if isinstance(value, (int, float)):
                if key not in features:
                    features[key] = []
                features[key].append(float(value))

    return features


def _calculate_psi(ref_values: List[float], curr_values: List[float], bins: int = 10) -> float:
    """Calculate Population Stability Index (PSI)."""
    if not ref_values or not curr_values:
        return 0.0

    import numpy as np

    ref_arr = np.array(ref_values)
    curr_arr = np.array(curr_values)

    # Create bins based on reference distribution
    _, bin_edges = np.histogram(ref_arr, bins=bins)

    # Add small epsilon to avoid division by zero
    eps = 1e-10

    ref_hist, _ = np.histogram(ref_arr, bins=bin_edges)
    curr_hist, _ = np.histogram(curr_arr, bins=bin_edges)

    ref_perc = (ref_hist + eps) / len(ref_arr)
    curr_perc = (curr_hist + eps) / len(curr_arr)

    psi = np.sum((curr_perc - ref_perc) * np.log(curr_perc / ref_perc))
    return float(psi)


def _calculate_ks(ref_values: List[float], curr_values: List[float]) -> float:
    """Calculate Kolmogorov-Smirnov statistic."""
    if not ref_values or not curr_values:
        return 0.0

    from scipy import stats

    try:
        ks_stat, _ = stats.ks_2samp(ref_values, curr_values)
        return float(ks_stat)
    except Exception:
        return 0.0


@shared_task(bind=True, max_retries=1, default_retry_delay=3600)
def retrain_models_check_task(self):
    """Check if models need retraining based on drift and performance."""
    return asyncio.run(_retrain_models_check_async())


async def _retrain_models_check_async() -> Dict[str, Any]:
    """Check if any models need retraining."""
    async with get_db() as db:
        result = await db.execute(
            select(ModelVersion).where(ModelVersion.stage == "production")
        )
        models = result.scalars().all()

        retrain_candidates = []

        for model in models:
            # Check recent drift reports
            drift_result = await db.execute(
                select(DriftReport).where(
                    DriftReport.module_name == model.module_name,
                    DriftReport.model_version == model.version,
                    DriftReport.created_at >= datetime.now(timezone.utc) - timedelta(days=7),
                    DriftReport.is_drift_detected == True,
                )
            )
            recent_drift = drift_result.scalars().all()

            # Check performance degradation
            perf_result = await db.execute(
                select(PredictionLog).where(
                    PredictionLog.module_name == model.module_name,
                    PredictionLog.model_version == model.version,
                    PredictionLog.created_at >= datetime.now(timezone.utc) - timedelta(days=7),
                )
            )
            recent_logs = perf_result.scalars().all()

            needs_retrain = False
            reasons = []

            if recent_drift:
                needs_retrain = True
                reasons.append(f"{len(recent_drift)} drift alerts in last 7 days")

            if recent_logs:
                avg_confidence = sum(log.confidence for log in recent_logs) / len(recent_logs)
                if avg_confidence < 0.7:
                    needs_retrain = True
                    reasons.append(f"Low average confidence: {avg_confidence:.2f}")

                # Check class distribution shift
                pred_dist = {}
                for log in recent_logs:
                    label = log.prediction.get("label", "unknown")
                    pred_dist[label] = pred_dist.get(label, 0) + 1

                # If one class dominates >95%, might indicate issue
                total = sum(pred_dist.values())
                for label, count in pred_dist.items():
                    if count / total > 0.95:
                        needs_retrain = True
                        reasons.append(f"Class imbalance: {label} = {count/total:.1%}")

            if needs_retrain:
                retrain_candidates.append({
                    "module": model.module_name,
                    "version": model.version,
                    "reasons": reasons,
                })

        return {
            "status": "completed",
            "models_checked": len(models),
            "retrain_candidates": retrain_candidates,
        }


@shared_task(bind=True, max_retries=1, default_retry_delay=3600)
def cleanup_old_audit_logs_task(self, retention_days: int = 365):
    """Clean up old audit logs beyond retention period."""
    return asyncio.run(_cleanup_old_audit_logs_async(retention_days))


async def _cleanup_old_audit_logs_async(retention_days: int) -> Dict[str, Any]:
    """Archive or delete old audit logs."""
    cutoff = datetime.now(timezone.utc) - timedelta(days=retention_days)

    async with get_db() as db:
        # Count logs to delete
        count_result = await db.execute(
            select(func.count(AuditEvent.id)).where(AuditEvent.created_at < cutoff)
        )
        count = count_result.scalar()

        if count == 0:
            return {"status": "completed", "deleted": 0}

        # Delete old logs
        delete_result = await db.execute(
            select(AuditEvent).where(AuditEvent.created_at < cutoff)
        )
        # In production, you'd archive to cold storage first
        # For now, just report count
        return {
            "status": "completed",
            "eligible_for_deletion": count,
            "action": "logged_only",
        }


@shared_task(bind=True, max_retries=1, default_retry_delay=3600)
def cleanup_old_prediction_logs_task(self, retention_days: int = 90):
    """Clean up old prediction logs beyond retention period."""
    return asyncio.run(_cleanup_old_prediction_logs_async(retention_days))


async def _cleanup_old_prediction_logs_async(retention_days: int) -> Dict[str, Any]:
    """Clean up old prediction logs."""
    cutoff = datetime.now(timezone.utc) - timedelta(days=retention_days)

    async with get_db() as db:
        # Count logs to delete
        count_result = await db.execute(
            select(func.count(PredictionLog.id)).where(PredictionLog.created_at < cutoff)
        )
        count = count_result.scalar()

        return {
            "status": "completed",
            "eligible_for_deletion": count,
            "action": "logged_only",
        }


@shared_task(bind=True, max_retries=1, default_retry_delay=3600)
def backup_database_task(self):
    """Trigger database backup (placeholder for actual backup)."""
    return asyncio.run(_backup_database_async())


async def _backup_database_async() -> Dict[str, Any]:
    """Trigger database backup."""
    # In production, this would call pg_dump or cloud backup API
    # For now, just log that backup should run
    return {
        "status": "completed",
        "message": "Backup triggered - implement pg_dump or cloud backup",
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }