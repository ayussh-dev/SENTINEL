"""
Message Intelligence Engine
Email/SMS phishing and social engineering detection.
"""
import re
import time
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from email.parser import BytesParser
from email.policy import default

from app.intelligence.base import (
    AnalysisRequest,
    AnalysisResult,
    GraphEntities,
    IntelligenceModule,
)


class MessageEngine(IntelligenceModule):
    """Email/SMS phishing and social engineering detection engine."""

    @property
    def module_name(self) -> str:
        return "message_engine"

    @property
    def supported_input_types(self) -> List[str]:
        return ["email", "sms"]

    async def analyze(self, request: AnalysisRequest) -> AnalysisResult:
        """Analyze message for phishing/social engineering."""
        start_time = time.time()

        content = request.raw_input.get("content", "")
        content_type = request.raw_input.get("content_type", "email")
        headers = request.raw_input.get("headers", {})

        if not content:
            raise ValueError("Message content is required")

        # Extract features
        features = self._extract_features(content, content_type, headers)

        # Threat intelligence lookup
        threat_intel_matches = await self._check_threat_intel(features)

        # Model prediction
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
        """Extract email, URLs, entities for graph."""
        content = request.raw_input.get("content", "")
        content_type = request.raw_input.get("content_type", "email")
        headers = request.raw_input.get("headers", {})

        entities = GraphEntities()

        # Email node
        message_id = headers.get("Message-ID", f"msg_{request.submission_id}")
        from_addr = headers.get("From", "")
        to_addrs = headers.get("To", "")
        subject = headers.get("Subject", "")

        entities.nodes.append({
            "type": "Email",
            "id": message_id,
            "properties": {
                "message_id": message_id,
                "from_addr": from_addr,
                "to_addrs": to_addrs,
                "subject": subject,
                "content_type": content_type,
                "risk_score": result.prediction.get("risk_score", 0),
            }
        })

        # Extract URLs
        urls = self._extract_urls(content)
        for url in urls:
            parsed = urlparse(url)
            entities.nodes.append({
                "type": "URL",
                "id": url,
                "properties": {
                    "normalized_url": url,
                    "domain": parsed.netloc,
                    "risk_score": 0,
                }
            })
            entities.relationships.append({
                "source": message_id,
                "target": url,
                "type": "CONTAINS",
                "properties": {"context": "email_body"}
            })

            # URL -> Domain
            if parsed.netloc:
                domain = parsed.netloc.lower()
                entities.nodes.append({
                    "type": "Domain",
                    "id": domain,
                    "properties": {"fqdn": domain}
                })
                entities.relationships.append({
                    "source": url,
                    "target": domain,
                    "type": "RESOLVES_TO",
                    "properties": {"resolution_type": "A"}
                })

        # Extract NER entities (basic regex-based for now)
        for entity_text, entity_type in self._extract_entities(content):
            entities.nodes.append({
                "type": entity_type,
                "id": entity_text,
                "properties": {"name": entity_text}
            })
            entities.relationships.append({
                "source": message_id,
                "target": entity_text,
                "type": "MENTIONS",
                "properties": {"context": "email_body"}
            })

        return entities

    def get_model_info(self) -> Dict[str, Any]:
        return {
            "model_type": "distilbert",
            "version": "1.0.0",
            "features": ["linguistic", "structural", "ner", "threat_intel"],
        }

    def _extract_features(self, content: str, content_type: str, headers: Dict[str, str]) -> Dict[str, Any]:
        """Extract linguistic and structural features."""
        features = {}

        # Linguistic features
        features["body_length"] = len(content)
        features["word_count"] = len(content.split())

        # Urgency keywords
        urgency_keywords = [
            "urgent", "immediately", "asap", "now", "quick", "hurry",
            "deadline", "expire", "last chance", "act now", "limited time"
        ]
        features["urgency_keywords"] = [kw for kw in urgency_keywords if kw in content.lower()]
        features["urgency_score"] = len(features["urgency_keywords"])

        # Authority keywords
        authority_keywords = [
            "security", "admin", "administrator", "support", "helpdesk",
            "IT department", "compliance", "legal", "official", "verified"
        ]
        features["authority_keywords"] = [kw for kw in authority_keywords if kw in content.lower()]

        # Fear/Threat keywords
        fear_keywords = [
            "suspended", "closed", "locked", "terminated", "unauthorized",
            "suspicious", "compromised", "breach", "hacked", "stolen",
            "fraud", "illegal", "legal action", "penalty"
        ]
        features["fear_keywords"] = [kw for kw in fear_keywords if kw in content.lower()]

        # Reward/Lure keywords
        reward_keywords = [
            "won", "winner", "prize", "reward", "bonus", "gift",
            "free", "discount", "offer", "congratulations", "selected"
        ]
        features["reward_keywords"] = [kw for kw in reward_keywords if kw in content.lower()]

        # Credential harvesting
        credential_keywords = [
            "password", "username", "login", "sign in", "credentials",
            "verify", "confirm", "update", "authenticate", "ssn",
            "social security", "credit card", "bank account"
        ]
        features["credential_keywords"] = [kw for kw in credential_keywords if kw in content.lower()]

        # Structural features
        features["url_count"] = len(self._extract_urls(content))
        features["has_html"] = "<html" in content.lower() or "<body" in content.lower()
        features["has_forms"] = "<form" in content.lower()

        # Header analysis
        features["from_addr"] = headers.get("From", "")
        features["reply_to"] = headers.get("Reply-To", "")
        features["reply_to_mismatch"] = (
            features["from_addr"].lower() != features["reply_to"].lower()
            if features["reply_to"] else False
        )

        return features

    def _extract_urls(self, text: str) -> List[str]:
        """Extract URLs from text."""
        url_pattern = r'https?://[^\s<>"\'\)]+'
        return re.findall(url_pattern, text)

    def _extract_entities(self, text: str) -> List[tuple]:
        """Extract named entities (basic regex-based)."""
        entities = []

        # Email addresses
        email_pattern = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
        for email in re.findall(email_pattern, text):
            entities.append((email, "EmailAddress"))

        # Money amounts
        money_pattern = r'\$\d+(?:,\d{3})*(?:\.\d{2})?'
        for money in re.findall(money_pattern, text):
            entities.append((money, "Money"))

        # Phone numbers (basic)
        phone_pattern = r'\b\d{3}[-.]?\d{3}[-.]?\d{4}\b'
        for phone in re.findall(phone_pattern, text):
            entities.append((phone, "PhoneNumber"))

        return entities

    async def _check_threat_intel(self, features: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Check threat intelligence for extracted URLs."""
        # TODO: Implement actual threat intel lookup
        return []

    def _predict(self, features: Dict[str, Any], threat_intel: List[Dict[str, Any]]) -> tuple:
        """Predict message classification."""
        risk_score = 0
        label = "benign"

        # Urgency
        risk_score += features.get("urgency_score", 0) * 5

        # Authority impersonation
        risk_score += len(features.get("authority_keywords", [])) * 3

        # Fear/Threat
        risk_score += len(features.get("fear_keywords", [])) * 4

        # Reward
        risk_score += len(features.get("reward_keywords", [])) * 3

        # Credential harvesting
        risk_score += len(features.get("credential_keywords", [])) * 8

        # Structural
        if features.get("reply_to_mismatch"):
            risk_score += 15
        if features.get("has_forms"):
            risk_score += 10

        # URLs
        url_count = features.get("url_count", 0)
        if url_count > 0:
            risk_score += min(url_count * 5, 20)

        # Threat intel
        if threat_intel:
            risk_score += 50

        if risk_score >= 70:
            label = "phishing"
        elif risk_score >= 40:
            label = "suspicious"

        return {"label": label, "risk_score": min(risk_score, 100)}, min(risk_score / 100, 1.0)

    def _build_indicators(self, features: Dict[str, Any], threat_intel: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Build indicator list."""
        indicators = []

        for kw in features.get("urgency_keywords", []):
            indicators.append({
                "type": "linguistic",
                "name": "urgency_language",
                "value": kw,
                "description": f"Urgency keyword: {kw}",
                "severity": "medium"
            })

        for kw in features.get("fear_keywords", []):
            indicators.append({
                "type": "linguistic",
                "name": "fear_language",
                "value": kw,
                "description": f"Fear/threat keyword: {kw}",
                "severity": "high"
            })

        for kw in features.get("credential_keywords", []):
            indicators.append({
                "type": "linguistic",
                "name": "credential_harvesting",
                "value": kw,
                "description": f"Credential harvesting indicator: {kw}",
                "severity": "critical"
            })

        if features.get("reply_to_mismatch"):
            indicators.append({
                "type": "structural",
                "name": "reply_to_mismatch",
                "value": True,
                "description": "Reply-To address differs from From address",
                "severity": "high"
            })

        for match in threat_intel:
            indicators.append({
                "type": "threat_intel",
                "name": f"{match.get('source', 'unknown')}_match",
                "value": match.get("value"),
                "description": match.get("description"),
                "severity": "critical",
                "source": match.get("source"),
                "confidence": match.get("confidence")
            })

        return indicators

    def _build_evidence(self, features: Dict[str, Any], threat_intel: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Build supporting evidence."""
        evidence = [
            {
                "type": "linguistic_analysis",
                "source": "message_engine",
                "details": f"Analyzed {features.get('word_count', 0)} words, {features.get('url_count', 0)} URLs"
            }
        ]
        for match in threat_intel:
            evidence.append({
                "type": "threat_intel",
                "source": match.get("source"),
                "details": match.get("description")
            })
        return evidence


# Import at bottom to avoid circular imports
from urllib.parse import urlparse