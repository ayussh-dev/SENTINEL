"""
Model Management API Routes
Model versioning, promotion, metrics, and drift monitoring.
"""
from datetime import datetime, timedelta, timezone
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import get_current_active_user, require_permission
from app.models.model_registry import ModelVersion, ModelDeployment, PredictionLog, DriftReport
from app.models.user import User
from app.schemas.model import (
    ModelVersionCreate,
    ModelVersionResponse,
    ModelPromoteRequest,
    ModelMetricsResponse,
    DriftReportResponse,
)

router = APIRouter(prefix="/models", tags=["Models"])


@router.get("", response_model=list[ModelVersionResponse])
async def list_models(
    current_user: Annotated[User, Depends(get_current_active_user)],
    db: AsyncSession = Depends(get_db),
    module_name: str | None = Query(None),
    stage: str | None = Query(None),
):
    """
    List all model versions.
    """
    query = select(ModelVersion)

    if module_name:
        query = query.where(ModelVersion.module_name == module_name)
    if stage:
        query = query.where(ModelVersion.stage == stage)

    query = query.order_by(ModelVersion.module_name, ModelVersion.created_at.desc())

    result = await db.execute(query)
    models = result.scalars().all()

    return [ModelVersionResponse.model_validate(m) for m in models]


@router.post("", response_model=ModelVersionResponse, status_code=status.HTTP_201_CREATED)
async def create_model_version(
    model_data: ModelVersionCreate,
    current_user: Annotated[User, Depends(require_permission("model:promote"))],
    db: AsyncSession = Depends(get_db),
):
    """
    Register a new model version.
    """
    model = ModelVersion(
        module_name=model_data.module_name,
        version=model_data.version,
        model_type=model_data.model_type,
        framework=model_data.framework,
        hyperparameters=model_data.hyperparameters,
        training_config=model_data.training_config,
        metrics=model_data.metrics,
        evaluation_dataset=model_data.evaluation_dataset,
        evaluation_date=model_data.evaluation_date,
        mlflow_run_id=model_data.mlflow_run_id,
        mlflow_experiment_id=model_data.mlflow_experiment_id,
        artifact_path=model_data.artifact_path,
    )
    db.add(model)
    await db.commit()
    await db.refresh(model)

    return ModelVersionResponse.model_validate(model)


@router.get("/{module_name}/versions", response_model=list[ModelVersionResponse])
async def list_module_versions(
    module_name: str,
    current_user: Annotated[User, Depends(get_current_active_user)],
    db: AsyncSession = Depends(get_db),
):
    """
    List all versions for a specific module.
    """
    query = select(ModelVersion).where(ModelVersion.module_name == module_name)
    query = query.order_by(ModelVersion.created_at.desc())

    result = await db.execute(query)
    models = result.scalars().all()

    return [ModelVersionResponse.model_validate(m) for m in models]


@router.post("/{module_name}/versions/{version}/promote", response_model=ModelVersionResponse)
async def promote_model(
    module_name: str,
    version: str,
    request: ModelPromoteRequest,
    current_user: Annotated[User, Depends(require_permission("model:promote"))],
    db: AsyncSession = Depends(get_db),
):
    """
    Promote a model version to a new stage.
    """
    result = await db.execute(
        select(ModelVersion).where(
            ModelVersion.module_name == module_name,
            ModelVersion.version == version,
        )
    )
    model = result.scalar_one_or_none()

    if not model:
        raise HTTPException(status_code=404, detail="Model version not found")

    # Demote current production model if promoting to production
    if request.stage == "production":
        await db.execute(
            select(ModelVersion).where(
                ModelVersion.module_name == module_name,
                ModelVersion.stage == "production",
            )
        ).update({"stage": "staging"})

    model.stage = request.stage
    model.promoted_by = current_user.id
    model.promoted_at = datetime.now(timezone.utc)

    # Create deployment record
    deployment = ModelDeployment(
        model_version_id=model.id,
        environment=request.stage,
        deployed_by=current_user.id,
        config=request.config,
    )
    db.add(deployment)

    await db.commit()
    await db.refresh(model)

    return ModelVersionResponse.model_validate(model)


@router.get("/metrics", response_model=ModelMetricsResponse)
async def get_model_metrics(
    current_user: Annotated[User, Depends(get_current_active_user)],
    db: AsyncSession = Depends(get_db),
    module_name: str = Query(...),
    version: str = Query(...),
    days: int = Query(7, ge=1, le=90),
):
    """
    Get model performance metrics from prediction logs.
    """
    from datetime import datetime, timedelta, timezone

    start_date = datetime.now(timezone.utc) - timedelta(days=days)

    # Get prediction logs
    query = select(PredictionLog).where(
        PredictionLog.module_name == module_name,
        PredictionLog.model_version == version,
        PredictionLog.created_at >= start_date,
    )

    result = await db.execute(query)
    logs = result.scalars().all()

    if not logs:
        raise HTTPException(status_code=404, detail="No prediction logs found")

    # Calculate metrics
    prediction_count = len(logs)
    prediction_distribution = {}
    total_confidence = 0
    latencies = []

    for log in logs:
        pred_label = log.prediction.get("label", "unknown")
        prediction_distribution[pred_label] = prediction_distribution.get(pred_label, 0) + 1
        total_confidence += log.confidence
        latencies.append(log.latency_ms)

    latencies.sort()
    avg_latency = sum(latencies) / len(latencies)
    p95_latency = latencies[int(len(latencies) * 0.95)]
    p99_latency = latencies[int(len(latencies) * 0.99)]

    return ModelMetricsResponse(
        module_name=module_name,
        version=version,
        period_days=days,
        prediction_count=prediction_count,
        prediction_distribution=prediction_distribution,
        avg_confidence=total_confidence / prediction_count,
        avg_latency_ms=avg_latency,
        p95_latency_ms=p95_latency,
        p99_latency_ms=p99_latency,
    )


@router.get("/drift", response_model=list[DriftReportResponse])
async def get_drift_reports(
    current_user: Annotated[User, Depends(get_current_active_user)],
    db: AsyncSession = Depends(get_db),
    module_name: str | None = Query(None),
    version: str | None = Query(None),
    days: int = Query(30, ge=1, le=365),
):
    """
    Get data drift reports.
    """
    from datetime import datetime, timedelta, timezone

    start_date = datetime.now(timezone.utc) - timedelta(days=days)

    query = select(DriftReport).where(DriftReport.created_at >= start_date)

    if module_name:
        query = query.where(DriftReport.module_name == module_name)
    if version:
        query = query.where(DriftReport.model_version == version)

    query = query.order_by(DriftReport.created_at.desc())

    result = await db.execute(query)
    reports = result.scalars().all()

    return [DriftReportResponse.model_validate(r) for r in reports]