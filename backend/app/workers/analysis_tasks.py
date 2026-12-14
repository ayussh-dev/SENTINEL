"""
Analysis Celery Tasks
Async processing for URL, message, and transaction analysis.
"""
import asyncio
import time
from datetime import datetime, timezone
from uuid import UUID

from celery import shared_task
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import async_session_maker
from app.core.security import get_current_user
from app.intelligence.base import (
    AnalysisRequest,
    AnalysisResult,
    AnalysisStatusResponse,
)
from app.intelligence.url_engine import URLEngine
from app.intelligence.message_engine import MessageEngine
from app.intelligence.transaction_engine import TransactionEngine
from app.intelligence.graph_engine import GraphEngine
from app.intelligence.risk_engine import RiskEngine
from app.models.evidence import Evidence, EvidenceType
from app.models.analysis import AnalysisResult as AnalysisResultModel
from app.models.case import Case


@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def analyze_evidence_task(self, evidence_id: str, case_id: str | None = None):
    """
    Main analysis task - routes to appropriate engine based on evidence type.
    """
    return asyncio.run(_analyze_evidence_async(evidence_id, case_id))


async def _analyze_evidence_async(evidence_id: str, case_id: str | None = None):
    """Async analysis implementation."""
    async with async_session_maker() as db:
        # Get evidence
        evidence = await db.get(Evidence, UUID(evidence_id))
        if not evidence:
            raise ValueError(f"Evidence {evidence_id} not found")

        # Update status to processing
        evidence.processing_status = "processing"
        evidence.processed_at = datetime.now(timezone.utc)
        await db.commit()

        # Route to appropriate engine
        engine_map = {
            EvidenceType.URL: URLEngine(),
            EvidenceType.EMAIL: MessageEngine(),
            EvidenceType.SMS: MessageEngine(),
            EvidenceType.TRANSACTION: TransactionEngine(),
        }

        engine = engine_map.get(evidence.evidence_type)
        if not engine:
            raise ValueError(f"No engine for evidence type: {evidence.evidence_type}")

        # Create analysis request
        request = AnalysisRequest(
            submission_id=evidence.id,
            raw_input=evidence.raw_content,
            metadata={
                "evidence_id": str(evidence.id),
                "case_id": case_id,
                "source": evidence.source,
            },
            options={},
        )

        # Preprocess
        request = await engine.preprocess(request)

        # Validate
        if not await engine.validate_input(request):
            raise ValueError("Input validation failed")

        # Analyze
        start_time = time.time()
        result = await engine.analyze(request)
        processing_time_ms = int((time.time() - start_time) * 1000)

        # Postprocess
        result = await engine.postprocess(request, result)

        # Store analysis result
        analysis_result = AnalysisResultModel(
            evidence_id=evidence.id,
            module_name=engine.module_name,
            model_version=result.model_version,
            model_type=engine.get_model_info().get("model_type", "unknown"),
            prediction=result.prediction,
            confidence=result.confidence,
            indicators=result.indicators,
            evidence=result.evidence,
            feature_vector=None,
            processing_time_ms=processing_time_ms,
            warnings=result.warnings,
            analyzed_at=result.analyzed_at,
        )
        db.add(analysis_result)

        # Extract and store graph entities
        graph_entities = engine.extract_graph_entities(request, result)
        if graph_entities.nodes or graph_entities.relationships:
            graph_engine = GraphEngine()
            await graph_engine.ingest_entities(graph_entities, case_id=case_id)

        # Update evidence status
        evidence.processing_status = "completed"
        await db.commit()

        # Run risk assessment if case_id provided
        if case_id:
            risk_engine = RiskEngine()
            await risk_engine.assess_case(UUID(case_id))

        return {
            "status": "completed",
            "analysis_id": str(analysis_result.id),
            "prediction": result.prediction,
            "confidence": result.confidence,
        }


@shared_task(bind=True)
def analyze_url_task(self, url: str, options: dict | None = None, case_id: str | None = None):
    """Analyze a URL directly (without evidence record)."""
    return asyncio.run(_analyze_url_async(url, options, case_id))


async def _analyze_url_async(url: str, options: dict | None = None, case_id: str | None = None):
    engine = URLEngine()
    request = AnalysisRequest(
        raw_input={"url": url},
        metadata={"source": "direct_url", "case_id": case_id},
        options=options or {},
    )
    result = await engine.analyze(request)
    return result


@shared_task(bind=True)
def analyze_message_task(self, content: str, content_type: str, headers: dict | None = None, options: dict | None = None, case_id: str | None = None):
    """Analyze a message directly."""
    return asyncio.run(_analyze_message_async(content, content_type, headers, options, case_id))


async def _analyze_message_async(content: str, content_type: str, headers: dict | None, options: dict | None, case_id: str | None):
    engine = MessageEngine()
    request = AnalysisRequest(
        raw_input={
            "content": content,
            "content_type": content_type,
            "headers": headers or {},
        },
        metadata={"source": "direct_message", "case_id": case_id},
        options=options or {},
    )
    result = await engine.analyze(request)
    return result


@shared_task(bind=True)
def analyze_transaction_task(self, transactions: list, account_profile: dict, options: dict | None = None, case_id: str | None = None):
    """Analyze transactions directly."""
    return asyncio.run(_analyze_transaction_async(transactions, account_profile, options, case_id))


async def _analyze_transaction_async(transactions: list, account_profile: dict, options: dict | None, case_id: str | None):
    engine = TransactionEngine()
    request = AnalysisRequest(
        raw_input={
            "transactions": transactions,
            "account_profile": account_profile,
        },
        metadata={"source": "direct_transaction", "case_id": case_id},
        options=options or {},
    )
    result = await engine.analyze(request)
    return result