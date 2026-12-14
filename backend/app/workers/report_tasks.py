"""
Report Generation Celery Tasks
PDF/JSON report generation for cases.
"""
import asyncio
import json
import os
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from uuid import UUID

from celery import shared_task
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.database import get_db
from app.core.config import settings
from app.models.case import Case
from app.models.evidence import Evidence
from app.models.analysis import AnalysisResult
from app.models.audit import AnalystNote, CaseTimeline, Report
from app.intelligence.risk_engine import RiskEngine
from app.intelligence.graph_engine import GraphEngine

try:
    from weasyprint import HTML
    WEASYPRINT_AVAILABLE = True
except ImportError:
    WEASYPRINT_AVAILABLE = False


@shared_task(bind=True, max_retries=2, default_retry_delay=60)
def generate_case_report_task(self, case_id: str, format: str = "pdf", title: str | None = None, sections: list | None = None, include_raw_evidence: bool = False, include_model_details: bool = False):
    """Generate case report (PDF or JSON)."""
    return asyncio.run(_generate_case_report_async(case_id, format, title, sections, include_raw_evidence, include_model_details))


async def _generate_case_report_async(
    case_id: str,
    format: str = "pdf",
    title: str | None = None,
    sections: list | None = None,
    include_raw_evidence: bool = False,
    include_model_details: bool = False,
) -> Dict[str, Any]:
    """Generate case report."""
    async with get_db() as db:
        case = await db.get(Case, UUID(case_id))
        if not case:
            return {"status": "error", "error": "Case not found"}

        # Default sections
        if sections is None:
            sections = [
                "summary",
                "evidence",
                "analysis",
                "graph",
                "timeline",
                "risk_assessment",
                "recommendations",
                "limitations",
            ]

        # Load case data with relationships
        result = await db.execute(
            select(Case)
            .options(
                selectinload(Case.evidence).selectinload(Evidence.analysis_results),
                selectinload(Case.notes),
                selectinload(Case.timeline),
                selectinload(Case.graph_entities),
            )
            .where(Case.id == UUID(case_id))
        )
        case = result.scalar_one_or_none()
        if not case:
            return {"status": "error", "error": "Case not found"}

        # Build report data
        report_data = await _build_report_data(case, sections, include_raw_evidence, include_model_details)

        # Generate report
        if format == "pdf":
            return await _generate_pdf_report(case, report_data, title)
        elif format == "json":
            return await _generate_json_report(case, report_data, title)
        else:
            return {"status": "error", "error": f"Unsupported format: {format}"}


async def _build_report_data(
    case: Case,
    sections: List[str],
    include_raw_evidence: bool,
    include_model_details: bool,
) -> Dict[str, Any]:
    """Build report data structure."""
    data = {
        "case": {
            "case_number": case.case_number,
            "title": case.title,
            "description": case.description,
            "status": case.status.value,
            "risk_level": case.risk_level.value if case.risk_level else None,
            "risk_score": case.risk_score,
            "risk_assessment": case.risk_assessment,
            "tags": case.tags,
            "priority": case.priority,
            "created_at": case.created_at.isoformat(),
            "updated_at": case.updated_at.isoformat(),
            "closed_at": case.closed_at.isoformat() if case.closed_at else None,
        },
        "generated_at": datetime.now(timezone.utc).isoformat(),
    }

    if "evidence" in sections:
        data["evidence"] = []
        for ev in case.evidence:
            ev_data = {
                "id": str(ev.id),
                "type": ev.evidence_type.value,
                "source": ev.source,
                "submitted_at": ev.submitted_at.isoformat(),
                "submitted_by": str(ev.submitted_by),
                "processing_status": ev.processing_status,
                "analysis_results": [],
            }
            for ar in ev.analysis_results:
                ar_data = {
                    "module": ar.module_name.value,
                    "prediction": ar.prediction.get("label", "unknown"),
                    "risk_score": ar.prediction.get("risk_score"),
                    "confidence": ar.confidence,
                    "model_version": ar.model_version,
                    "indicators": ar.indicators,
                    "analyzed_at": ar.analyzed_at.isoformat(),
                }
                if include_model_details:
                    ar_data["model_type"] = ar.model_type
                    ar_data["feature_vector"] = ar.feature_vector
                ev_data["analysis_results"].append(ar_data)

            if include_raw_evidence:
                ev_data["raw_content"] = ev.raw_content
                ev_data["normalized_content"] = ev.normalized_content

            data["evidence"].append(ev_data)

    if "timeline" in sections:
        data["timeline"] = []
        for event in case.timeline:
            data["timeline"].append({
                "event_type": event.event_type,
                "title": event.event_title,
                "description": event.event_description,
                "actor_id": str(event.actor_id) if event.actor_id else None,
                "metadata": event.metadata,
                "created_at": event.created_at.isoformat(),
            })

    if "risk_assessment" in sections:
        data["risk_assessment"] = case.risk_assessment

    if "graph" in sections:
        data["graph_entities"] = []
        for ge in case.graph_entities:
            data["graph_entities"].append({
                "entity_type": ge.entity_type,
                "entity_value": ge.entity_value,
                "properties": ge.entity_properties,
                "linked_at": ge.linked_at.isoformat(),
                "link_reason": ge.link_reason,
            })

    if "notes" in sections:
        data["notes"] = []
        for note in case.notes:
            data["notes"].append({
                "content": note.content,
                "note_type": note.note_type,
                "author_id": str(note.author_id),
                "is_private": note.is_private,
                "created_at": note.created_at.isoformat(),
                "updated_at": note.updated_at.isoformat(),
            })

    if "recommendations" in sections:
        data["recommendations"] = _generate_recommendations(case)

    if "limitations" in sections:
        data["limitations"] = _generate_limitations(case)

    return data


def _generate_recommendations(case: Case) -> List[str]:
    """Generate investigation recommendations based on case data."""
    recommendations = []

    if case.risk_level in ("critical", "high"):
        recommendations.append("Prioritize immediate containment and eradication actions")
        recommendations.append("Notify relevant stakeholders and management immediately")

    if case.risk_assessment:
        factors = case.risk_assessment.get("factors", [])
        for factor in factors:
            if factor.get("contribution", 0) > 20:
                category = factor.get("category", "")
                if category == "model_predictions":
                    recommendations.append("Validate ML model predictions with manual review")
                elif category == "threat_intel":
                    recommendations.append("Cross-reference threat intelligence with internal logs")
                elif category == "graph_relationships":
                    recommendations.append("Investigate connected entities for lateral movement")
                elif category == "behavioral_anomalies":
                    recommendations.append("Review anomalous behavior patterns for insider threat")

    if not recommendations:
        recommendations.append("Continue monitoring for additional indicators")
        recommendations.append("Document findings and close case if no further action needed")

    return recommendations


def _generate_limitations(case: Case) -> List[str]:
    """Generate limitations and caveats for the report."""
    limitations = [
        "ML model predictions are probabilistic and may contain false positives/negatives",
        "Threat intelligence feeds may have gaps or delays in coverage",
        "Graph relationships are inferred and may not represent actual causation",
        "Risk scores are relative and context-dependent",
    ]

    if case.risk_assessment:
        uncertainty = case.risk_assessment.get("uncertainty", 0)
        if uncertainty > 0.5:
            limitations.append(f"High uncertainty ({uncertainty:.0%}) in risk assessment due to limited evidence")

    evidence_count = len(case.evidence) if case.evidence else 0
    if evidence_count < 3:
        limitations.append(f"Limited evidence ({evidence_count} items) may affect assessment accuracy")

    return limitations


async def _generate_pdf_report(case: Case, report_data: Dict[str, Any], title: str | None) -> Dict[str, Any]:
    """Generate PDF report using WeasyPrint."""
    if not WEASYPRINT_AVAILABLE:
        return {"status": "error", "error": "WeasyPrint not available"}

    # HTML template
    html_template = _build_html_template(case, report_data, title or f"Investigation Report: {case.case_number}")

    # Ensure output directory exists
    output_dir = settings.REPORT_OUTPUT_DIR
    os.makedirs(output_dir, exist_ok=True)

    # Generate filename
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    filename = f"{case.case_number}_{timestamp}.pdf"
    filepath = os.path.join(output_dir, filename)

    # Generate PDF
    HTML(string=html_template).write_pdf(filepath)

    # Get file size
    file_size = os.path.getsize(filepath)

    # Compute hash
    import hashlib
    with open(filepath, "rb") as f:
        content_hash = hashlib.sha256(f.read()).hexdigest()

    return {
        "status": "completed",
        "format": "pdf",
        "file_path": filepath,
        "file_size": file_size,
        "content_hash": content_hash,
    }


async def _generate_json_report(case: Case, report_data: Dict[str, Any], title: str | None) -> Dict[str, Any]:
    """Generate JSON report."""
    output_dir = settings.REPORT_OUTPUT_DIR
    os.makedirs(output_dir, exist_ok=True)

    timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    filename = f"{case.case_number}_{timestamp}.json"
    filepath = os.path.join(output_dir, filename)

    with open(filepath, "w") as f:
        json.dump(report_data, f, indent=2, default=str)

    file_size = os.path.getsize(filepath)

    import hashlib
    with open(filepath, "rb") as f:
        content_hash = hashlib.sha256(f.read()).hexdigest()

    return {
        "status": "completed",
        "format": "json",
        "file_path": filepath,
        "file_size": file_size,
        "content_hash": content_hash,
    }


def _build_html_template(case: Case, report_data: Dict[str, Any], title: str) -> str:
    """Build HTML template for PDF report."""
    return f"""
<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <title>{title}</title>
    <style>
        body {{ font-family: Arial, sans-serif; margin: 40px; line-height: 1.6; }}
        .header {{ border-bottom: 2px solid #333; padding-bottom: 20px; margin-bottom: 30px; }}
        .case-info {{ display: grid; grid-template-columns: 1fr 1fr; gap: 20px; margin-bottom: 30px; }}
        .info-box {{ background: #f5f5f5; padding: 15px; border-radius: 5px; }}
        .info-label {{ font-weight: bold; color: #666; font-size: 0.9em; }}
        .info-value {{ font-size: 1.1em; }}
        .risk-critical {{ color: #dc3545; font-weight: bold; }}
        .risk-high {{ color: #fd7e14; font-weight: bold; }}
        .risk-medium {{ color: #ffc107; font-weight: bold; }}
        .risk-low {{ color: #28a745; font-weight: bold; }}
        .section {{ margin-top: 30px; }}
        .section h2 {{ border-bottom: 1px solid #ddd; padding-bottom: 10px; }}
        .evidence-item {{ border: 1px solid #ddd; padding: 15px; margin: 10px 0; border-radius: 5px; }}
        .indicator {{ padding: 5px 10px; margin: 5px; border-radius: 3px; display: inline-block; font-size: 0.85em; }}
        .indicator-critical {{ background: #dc3545; color: white; }}
        .indicator-high {{ background: #fd7e14; color: white; }}
        .indicator-medium {{ background: #ffc107; color: black; }}
        .indicator-low {{ background: #28a745; color: white; }}
        table {{ width: 100%; border-collapse: collapse; margin: 15px 0; }}
        th, td {{ border: 1px solid #ddd; padding: 8px; text-align: left; }}
        th {{ background: #f5f5f5; }}
        .footer {{ margin-top: 50px; padding-top: 20px; border-top: 1px solid #ddd; color: #666; font-size: 0.9em; }}
    </style>
</head>
<body>
    <div class="header">
        <h1>{report_data.get('generated_at', '')}</h1>
        <h2>{report_data.get('case', {}).get('case_number', '')}</h2>
    </div>

    <div class="case-info">
        <div class="info-box">
            <div class="info-label">Case Title</div>
            <div class="info-value">{report_data.get('case', {}).get('title', 'N/A')}</div>
        </div>
        <div class="info-box">
            <div class="info-label">Status</div>
            <div class="info-value">{report_data.get('case', {}).get('status', 'N/A')}</div>
        </div>
        <div class="info-box">
            <div class="info-label">Risk Level</div>
            <div class="info-value risk-{report_data.get('case', {}).get('risk_level', '').lower()}">
                {report_data.get('case', {}).get('risk_level', 'N/A')}
            </div>
        </div>
        <div class="info-box">
            <div class="info-label">Risk Score</div>
            <div class="info-value">{report_data.get('case', {}).get('risk_score', 'N/A')}</div>
        </div>
    </div>

    <div class="section">
        <h2>Risk Assessment</h2>
        <p>Overall Risk Score: {report_data.get('case', {}).get('risk_score', 'N/A')}</p>
        <p>Risk Level: <span class="risk-{report_data.get('case', {}).get('risk_level', '').lower()}">{report_data.get('case', {}).get('risk_level', 'N/A')}</span></p>
        <p>Uncertainty: {report_data.get('case', {}).get('risk_assessment', {}).get('uncertainty', 'N/A')}</p>
    </div>

    <div class="section">
        <h2>Evidence Summary</h2>
        <p>Total Evidence Items: {len(report_data.get('evidence', []))}</p>
        <table>
            <thead>
                <tr><th>ID</th><th>Type</th><th>Source</th><th>Status</th><th>Submitted</th></tr>
            </thead>
            <tbody>
                {''.join(f'<tr><td>{e["id"][:8]}</td><td>{e["type"]}</td><td>{e["source"]}</td><td>{e["processing_status"]}</td><td>{e["submitted_at"]}</td></tr>' for e in report_data.get('evidence', []))}
            </tbody>
        </table>
    </div>

    <div class="section">
        <h2>Timeline</h2>
        <table>
            <thead>
                <tr><th>Time</th><th>Event</th><th>Description</th><th>Actor</th></tr>
            </thead>
            <tbody>
                {''.join(f'<tr><td>{t["created_at"]}</td><td>{t["event_type"]}</td><td>{t["title"]}</td><td>{t["actor_id"] or "System"}</td></tr>' for t in report_data.get('timeline', []))}
            </tbody>
        </table>
    </div>

    <div class="section">
        <h2>Recommendations</h2>
        <ul>
            {''.join(f'<li>{r}</li>' for r in report_data.get('recommendations', []))}
        </ul>
    </div>

    <div class="section">
        <h2>Limitations</h2>
        <ul>
            {''.join(f'<li>{l}</li>' for l in report_data.get('limitations', []))}
        </ul>
    </div>

    <div class="footer">
        <p>Generated by SENTINEL on {report_data.get('generated_at', '')}</p>
        <p>Case: {report_data.get('case', {}).get('case_number', '')} | Classification: INTERNAL USE ONLY</p>
    </div>
</body>
</html>
"""