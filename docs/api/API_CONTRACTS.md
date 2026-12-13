# API Contracts
## SENTINEL - AI-Powered Digital Fraud & Threat Intelligence Platform

**Version:** 1.0  
**Date:** 2026-12-13  
**Status:** Draft - Milestone 0  
**Base URL:** `/api/v1`  
**Authentication:** Bearer Token (JWT)

---

## 1. Common Patterns

### 1.1 Response Envelope

**Success Response:**
```json
{
  "success": true,
  "data": {},
  "meta": {
    "request_id": "550e8400-e29b-41d4-a716-446655440000",
    "timestamp": "2026-12-13T10:30:45.123Z",
    "version": "1.0"
  }
}
```

**Error Response:**
```json
{
  "success": false,
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "Invalid input data",
    "details": {
      "field_errors": {
        "url": "Must be a valid URL"
      }
    }
  },
  "meta": {
    "request_id": "550e8400-e29b-41d4-a716-446655440000",
    "timestamp": "2026-12-13T10:30:45.123Z"
  }
}
```

**Paginated Response:**
```json
{
  "success": true,
  "data": [...],
  "pagination": {
    "page": 1,
    "page_size": 20,
    "total_items": 150,
    "total_pages": 8,
    "has_next": true,
    "has_prev": false
  },
  "meta": {
    "request_id": "550e8400-e29b-41d4-a716-446655440000",
    "timestamp": "2026-12-13T10:30:45.123Z"
  }
}
```

### 1.2 Error Codes

| Code | HTTP Status | Description |
|------|-------------|-------------|
| `VALIDATION_ERROR` | 400 | Request body validation failed |
| `UNAUTHORIZED` | 401 | Missing or invalid authentication |
| `FORBIDDEN` | 403 | Insufficient permissions |
| `NOT_FOUND` | 404 | Resource not found |
| `CONFLICT` | 409 | Resource conflict (duplicate) |
| `RATE_LIMITED` | 429 | Too many requests |
| `INTERNAL_ERROR` | 500 | Unexpected server error |
| `SERVICE_UNAVAILABLE` | 503 | Dependency unavailable |
| `MODEL_NOT_FOUND` | 404 | Requested model version not found |
| `ANALYSIS_FAILED` | 500 | Analysis module error |

### 1.3 Common Query Parameters

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `page` | integer | 1 | Page number (1-indexed) |
| `page_size` | integer | 20 | Items per page (max 100) |
| `sort` | string | `-created_at` | Sort field (prefix `-` for desc) |
| `filter` | object | {} | Filter conditions |

---

## 2. Authentication Endpoints

### 2.1 POST `/auth/login`

**Request:**
```json
{
  "email": "analyst@company.com",
  "password": "securePassword123",
  "remember_me": false
}
```

**Response (200):**
```json
{
  "success": true,
  "data": {
    "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
    "refresh_token": "dGhpcyBpcyBhIHJlZnJlc2ggdG9rZW4...",
    "token_type": "bearer",
    "expires_in": 900,
    "user": {
      "id": "550e8400-e29b-41d4-a716-446655440000",
      "email": "analyst@company.com",
      "full_name": "John Analyst",
      "role": "analyst",
      "mfa_enabled": false
    }
  }
}
```

### 2.2 POST `/auth/register` (Admin only)

**Request:**
```json
{
  "email": "newuser@company.com",
  "password": "securePassword123",
  "full_name": "Jane User",
  "role": "analyst"
}
```

### 2.3 POST `/auth/refresh`

**Request:**
```json
{
  "refresh_token": "dGhpcyBpcyBhIHJlZnJlc2ggdG9rZW4..."
}
```

### 2.4 POST `/auth/logout`

**Request:** (Bearer token in header)
```json
{}
```

### 2.5 GET `/auth/me`

**Response (200):**
```json
{
  "success": true,
  "data": {
    "id": "550e8400-e29b-41d4-a716-446655440000",
    "email": "analyst@company.com",
    "full_name": "John Analyst",
    "role": "analyst",
    "is_active": true,
    "mfa_enabled": false,
    "last_login": "2026-12-13T09:15:00Z",
    "created_at": "2026-11-01T10:00:00Z"
  }
}
```

---

## 3. Analysis Endpoints

### 3.1 POST `/analyze/url`

**Request:**
```json
{
  "url": "http://suspicious-example.com/login?redirect=evil.com",
  "options": {
    "follow_redirects": true,
    "max_redirects": 5,
    "timeout_seconds": 10,
    "check_threat_intel": true,
    "extract_cert": false
  },
  "metadata": {
    "source": "user_submission",
    "reference_id": "optional-external-id"
  }
}
```

**Response (202 - Accepted for async) or (200 - Sync):**
```json
{
  "success": true,
  "data": {
    "submission_id": "550e8400-e29b-41d4-a716-446655440001",
    "status": "completed",
    "analysis": {
      "module": "url_engine",
      "model_version": "1.2.0",
      "prediction": {
        "label": "phishing",
        "probability": 0.94,
        "all_probabilities": {
          "benign": 0.02,
          "suspicious": 0.04,
          "phishing": 0.94,
          "malware": 0.00
        }
      },
      "confidence": 0.91,
      "indicators": [
        {
          "type": "lexical",
          "name": "suspicious_tld",
          "value": ".xyz",
          "description": "High-risk TLD commonly used in phishing",
          "severity": "medium"
        },
        {
          "type": "lexical",
          "name": "url_entropy",
          "value": 4.2,
          "description": "High character entropy suggests algorithmic generation",
          "severity": "medium"
        },
        {
          "type": "domain",
          "name": "domain_age",
          "value": 3,
          "description": "Domain registered 3 days ago",
          "severity": "high"
        },
        {
          "type": "threat_intel",
          "name": "phishtank_match",
          "value": "phishtank_id_12345",
          "description": "Found in PhishTank database",
          "severity": "critical",
          "source": "phishtank",
          "confidence": 0.99
        }
      ],
      "evidence": [
        {
          "type": "model_prediction",
          "source": "xgboost_v1.2.0",
          "details": "Ensemble of 100 trees, 45 features"
        },
        {
          "type": "threat_intel",
          "source": "PhishTank",
          "details": "Verified phishing URL reported 2026-12-10"
        }
      ],
      "extracted_entities": {
        "url": "http://suspicious-example.com/login?redirect=evil.com",
        "normalized_url": "http://suspicious-example.com/login?redirect=evil.com",
        "domain": "suspicious-example.com",
        "registrable_domain": "suspicious-example.com",
        "subdomain": "",
        "tld": "com",
        "ip_addresses": ["192.0.2.1"],
        "redirect_chain": []
      },
      "processing_time_ms": 245,
      "warnings": []
    }
  }
}
```

### 3.2 POST `/analyze/message`

**Request:**
```json
{
  "content": "From: security@paypal.com\nTo: victim@example.com\nSubject: Urgent: Account Suspended\n\nDear Customer,\nYour PayPal account has been suspended due to suspicious activity. Click here to verify: http://paypal-verify.xyz/login\n\nRegards,\nPayPal Security Team",
  "content_type": "email",  // or "sms"
  "headers": {
    "Message-ID": "<abc123@paypal.com>",
    "Date": "Wed, 13 Dec 2026 10:30:00 +0000",
    "Received": ["from mail.paypal.com (192.0.2.1) by mx.example.com"]
  },
  "options": {
    "extract_urls": true,
    "analyze_urls": true,
    "ner_model": "distilbert",
    "check_threat_intel": true
  },
  "metadata": {
    "source": "user_submission"
  }
}
```

**Response (200):**
```json
{
  "success": true,
  "data": {
    "submission_id": "550e8400-e29b-41d4-a716-446655440002",
    "status": "completed",
    "analysis": {
      "module": "message_engine",
      "model_version": "2.1.0",
      "prediction": {
        "label": "phishing",
        "probability": 0.96,
        "all_probabilities": {
          "benign": 0.01,
          "spam": 0.03,
          "phishing": 0.96
        }
      },
      "confidence": 0.93,
      "indicators": [
        {
          "type": "linguistic",
          "name": "urgency_language",
          "value": ["urgent", "suspended", "immediately"],
          "description": "High urgency language detected",
          "severity": "high",
          "spans": [{"start": 45, "end": 51, "text": "Urgent"}, {"start": 60, "end": 69, "text": "suspended"}]
        },
        {
          "type": "linguistic",
          "name": "brand_impersonation",
          "value": "PayPal",
          "description": "Impersonates PayPal brand",
          "severity": "critical",
          "spans": [{"start": 18, "end": 24, "text": "PayPal"}, {"start": 200, "end": 206, "text": "PayPal"}]
        },
        {
          "type": "structural",
          "name": "credential_harvesting_link",
          "value": "http://paypal-verify.xyz/login",
          "description": "Link to credential harvesting page",
          "severity": "critical",
          "spans": [{"start": 150, "end": 185, "text": "http://paypal-verify.xyz/login"}]
        },
        {
          "type": "threat_intel",
          "name": "url_match",
          "value": "paypal-verify.xyz",
          "description": "Domain found in OpenPhish feed",
          "severity": "critical",
          "source": "openphish",
          "confidence": 0.98
        }
      ],
      "evidence": [
        {
          "type": "model_prediction",
          "source": "distilbert_v2.1.0",
          "details": "Fine-tuned DistilBERT on phishing email corpus"
        }
      ],
      "extracted_entities": {
        "urls": [
          {
            "url": "http://paypal-verify.xyz/login",
            "normalized_url": "http://paypal-verify.xyz/login",
            "domain": "paypal-verify.xyz",
            "position": 150
          }
        ],
        "ner": [
          {"type": "ORG", "text": "PayPal", "start": 18, "end": 24, "confidence": 0.99},
          {"type": "ORG", "text": "PayPal", "text": "PayPal Security Team", "start": 200, "end": 219, "confidence": 0.95}
        ],
        "email_metadata": {
          "from_addr": "security@paypal.com",
          "to_addrs": ["victim@example.com"],
          "subject": "Urgent: Account Suspended",
          "message_id": "<abc123@paypal.com>"
        }
      },
      "processing_time_ms": 850,
      "warnings": []
    }
  }
}
```

### 3.3 POST `/analyze/transaction`

**Request:**
```json
{
  "transactions": [
    {
      "txn_id": "txn_001",
      "account_id": "acc_12345",
      "amount": 2500.00,
      "currency": "USD",
      "timestamp": "2026-12-13T02:30:00Z",
      "txn_type": "debit",
      "status": "completed",
      "merchant_name": "Unknown Electronics",
      "merchant_category": "5732",
      "merchant_country": "US",
      "counterparty_account": "acc_99999",
      "counterparty_name": "John Doe",
      "counterparty_country": "NG",
      "channel": "online",
      "device_fingerprint": "fp_abc123",
      "ip_address": "41.204.0.1"
    },
    {
      "txn_id": "txn_002",
      "account_id": "acc_12345",
      "amount": 150.00,
      "currency": "USD",
      "timestamp": "2026-12-13T02:35:00Z",
      "txn_type": "debit",
      "status": "completed",
      "merchant_name": "Gas Station",
      "merchant_category": "5541",
      "merchant_country": "US",
      "channel": "pos"
    }
  ],
  "account_profile": {
    "account_id": "acc_12345",
    "type": "checking",
    "institution": "Bank of Example",
    "currency": "USD",
    "kyc_status": "verified",
    "historical_transactions": 150
  },
  "options": {
    "models": ["isolation_forest", "xgboost"],
    "threshold_percentile": 95
  },
  "metadata": {
    "source": "api_batch"
  }
}
```

**Response (200):**
```json
{
  "success": true,
  "data": {
    "submission_id": "550e8400-e29b-41d4-a716-446655440003",
    "status": "completed",
    "analysis": {
      "module": "transaction_engine",
      "model_version": "1.0.0",
      "results": [
        {
          "txn_id": "txn_001",
          "prediction": {
            "label": "anomalous",
            "anomaly_score": 0.92,
            "is_anomalous": true
          },
          "confidence": 0.88,
          "indicators": [
            {
              "type": "behavioral",
              "name": "high_amount_zscore",
              "value": 4.2,
              "description": "Amount 4.2 standard deviations above account mean",
              "severity": "high"
            },
            {
              "type": "geographic",
              "name": "high_risk_country",
              "value": "NG",
              "description": "Counterparty in high-risk country (Nigeria)",
              "severity": "high"
            },
            {
              "type": "velocity",
              "name": "burst_pattern",
              "value": 2,
              "description": "2 transactions in 5 minutes (unusual for this account)",
              "severity": "medium"
            },
            {
              "type": "merchant",
              "name": "unknown_merchant",
              "value": "Unknown Electronics",
              "description": "Merchant not in account's historical patterns",
              "severity": "medium"
            }
          ],
          "feature_contributions": {
            "amount_zscore": 0.35,
            "counterparty_country_risk": 0.28,
            "velocity_5min": 0.15,
            "merchant_novelty": 0.12,
            "channel_risk": 0.10
          }
        },
        {
          "txn_id": "txn_002",
          "prediction": {
            "label": "normal",
            "anomaly_score": 0.12,
            "is_anomalous": false
          },
          "confidence": 0.95,
          "indicators": [],
          "feature_contributions": {}
        }
      ],
      "account_summary": {
        "account_id": "acc_12345",
        "risk_level": "high",
        "anomalous_txn_count": 1,
        "total_analyzed": 2
      },
      "processing_time_ms": 180,
      "warnings": []
    }
  }
}
```

### 3.4 GET `/analyze/status/{submission_id}`

**Response (200):**
```json
{
  "success": true,
  "data": {
    "submission_id": "550e8400-e29b-41d4-a716-446655440001",
    "status": "completed",  // pending, processing, completed, failed
    "progress": 100,
    "started_at": "2026-12-13T10:30:45.000Z",
    "completed_at": "2026-12-13T10:30:45.245Z",
    "error": null
  }
}
```

---

## 4. Case Management Endpoints

### 4.1 POST `/cases`

**Request:**
```json
{
  "title": "Phishing Campaign Targeting PayPal Users",
  "description": "Multiple reports of PayPal phishing emails with similar infrastructure",
  "evidence_ids": [
    "550e8400-e29b-41d4-a716-446655440010",
    "550e8400-e29b-41d4-a716-446655440011"
  ],
  "tags": ["phishing", "paypal", "credential_harvesting"],
  "priority": 5,
  "assignee_id": "550e8400-e29b-41d4-a716-446655440000"
}
```

**Response (201):**
```json
{
  "success": true,
  "data": {
    "id": "550e8400-e29b-41d4-a716-446655440020",
    "case_number": "SNT-2026-000042",
    "title": "Phishing Campaign Targeting PayPal Users",
    "description": "Multiple reports of PayPal phishing emails with similar infrastructure",
    "creator_id": "550e8400-e29b-41d4-a716-446655440000",
    "assignee_id": "550e8400-e29b-41d4-a716-446655440000",
    "status": "open",
    "risk_level": "high",
    "risk_score": 82.5,
    "tags": ["phishing", "paypal", "credential_harvesting"],
    "priority": 5,
    "created_at": "2026-12-13T10:35:00.000Z",
    "updated_at": "2026-12-13T10:35:00.000Z"
  }
}
```

### 4.2 GET `/cases`

**Query Parameters:** `page`, `page_size`, `sort`, `filter` (status, risk_level, assignee_id, creator_id, tags, date_from, date_to)

**Response (200):**
```json
{
  "success": true,
  "data": [
    {
      "id": "550e8400-e29b-41d4-a716-446655440020",
      "case_number": "SNT-2026-000042",
      "title": "Phishing Campaign Targeting PayPal Users",
      "status": "open",
      "risk_level": "high",
      "risk_score": 82.5,
      "creator_name": "John Analyst",
      "assignee_name": "John Analyst",
      "evidence_count": 2,
      "analysis_count": 3,
      "created_at": "2026-12-13T10:35:00.000Z",
      "updated_at": "2026-12-13T10:35:00.000Z"
    }
  ],
  "pagination": {
    "page": 1,
    "page_size": 20,
    "total_items": 1,
    "total_pages": 1
  }
}
```

### 4.3 GET `/cases/{case_id}`

**Response (200):**
```json
{
  "success": true,
  "data": {
    "id": "550e8400-e29b-41d4-a716-446655440020",
    "case_number": "SNT-2026-000042",
    "title": "Phishing Campaign Targeting PayPal Users",
    "description": "Multiple reports of PayPal phishing emails with similar infrastructure",
    "creator_id": "550e8400-e29b-41d4-a716-446655440000",
    "assignee_id": "550e8400-e29b-41d4-a716-446655440000",
    "status": "open",
    "risk_level": "high",
    "risk_score": 82.5,
    "risk_assessment": {
      "score": 82.5,
      "level": "high",
      "factors": [
        {"category": "model_predictions", "score": 90, "weight": 0.35, "contribution": 31.5},
        {"category": "threat_intelligence", "score": 85, "weight": 0.25, "contribution": 21.25},
        {"category": "graph_relationships", "score": 75, "weight": 0.20, "contribution": 15.0},
        {"category": "behavioral_anomalies", "score": 60, "weight": 0.15, "contribution": 9.0},
        {"category": "analyst_feedback", "score": 50, "weight": 0.05, "contribution": 2.5}
      ],
      "uncertainty": 0.15,
      "evidence_coverage": 0.85,
      "last_updated": "2026-12-13T10:40:00.000Z"
    },
    "tags": ["phishing", "paypal", "credential_harvesting"],
    "priority": 5,
    "due_date": null,
    "created_at": "2026-12-13T10:35:00.000Z",
    "updated_at": "2026-12-13T10:40:00.000Z",
    "closed_at": null,
    "evidence": [
      {
        "id": "550e8400-e29b-41d4-a716-446655440010",
        "evidence_type": "email",
        "source": "user_submission",
        "submitted_at": "2026-12-13T10:30:00.000Z",
        "analysis_results": [
          {
            "module": "message_engine",
            "prediction": "phishing",
            "confidence": 0.93,
            "model_version": "2.1.0"
          }
        ]
      }
    ]
  }
}
```

### 4.4 PATCH `/cases/{case_id}`

**Request:**
```json
{
  "status": "investigating",
  "assignee_id": "550e8400-e29b-41d4-a716-446655440001",
  "tags": ["phishing", "paypal", "credential_harvesting", "active"],
  "priority": 8
}
```

### 4.5 GET `/cases/{case_id}/graph`

**Query Parameters:** `depth` (default 2), `node_types`, `relationship_types`, `limit` (default 500)

**Response (200):**
```json
{
  "success": true,
  "data": {
    "nodes": [
      {
        "id": "email_abc123",
        "type": "Email",
        "label": "Urgent: Account Suspended",
        "properties": {
          "message_id": "<abc123@paypal.com>",
          "from_addr": "security@paypal.com",
          "risk_score": 95,
          "risk_level": "critical"
        }
      },
      {
        "id": "url_paypal-verify.xyz",
        "type": "URL",
        "label": "http://paypal-verify.xyz/login",
        "properties": {
          "normalized_url": "http://paypal-verify.xyz/login",
          "domain": "paypal-verify.xyz",
          "risk_score": 98,
          "risk_level": "critical"
        }
      },
      {
        "id": "domain_paypal-verify.xyz",
        "type": "Domain",
        "label": "paypal-verify.xyz",
        "properties": {
          "fqdn": "paypal-verify.xyz",
          "risk_score": 90,
          "risk_level": "high"
        }
      }
    ],
    "relationships": [
      {
        "id": "rel_1",
        "type": "CONTAINS",
        "source": "email_abc123",
        "target": "url_paypal-verify.xyz",
        "properties": {
          "position": 150,
          "confidence": 0.99
        }
      },
      {
        "id": "rel_2",
        "type": "RESOLVES_TO",
        "source": "url_paypal-verify.xyz",
        "target": "domain_paypal-verify.xyz",
        "properties": {
          "resolution_type": "A",
          "timestamp": "2026-12-13T10:30:00.000Z"
        }
      }
    ],
    "stats": {
      "node_count": 3,
      "relationship_count": 2,
      "max_depth": 2
    }
  }
}
```

### 4.6 POST `/cases/{case_id}/evidence`

**Request:**
```json
{
  "evidence_type": "url",
  "raw_content": {
    "url": "http://another-paypal-fake.xyz/verify"
  },
  "source": "analyst_added",
  "provenance": {
    "collected_by": "analyst_john",
    "collection_method": "manual_research",
    "source_url": "https://twitter.com/security_researcher/status/123"
  }
}
```

### 4.7 GET `/cases/{case_id}/evidence`

### 4.8 POST `/cases/{case_id}/notes`

**Request:**
```json
{
  "content": "Found additional infrastructure sharing the same hosting provider (AS12345). The domain paypal-verify.xyz and another-paypal-fake.xyz both resolve to IPs in the same /24 range.",
  "note_type": "finding",
  "metadata": {
    "linked_entities": ["domain_paypal-verify.xyz", "domain_another-paypal-fake.xyz"],
    "tags": ["infrastructure", "hosting"]
  }
}
```

### 4.9 GET `/cases/{case_id}/notes`

### 4.10 POST `/cases/{case_id}/report`

**Request:**
```json
{
  "format": "pdf",  // or "json"
  "title": "Investigation Report: PayPal Phishing Campaign",
  "sections": ["summary", "evidence", "analysis", "graph", "timeline", "risk_assessment", "recommendations", "limitations"],
  "include_raw_evidence": true,
  "include_model_details": true
}
```

**Response (200):**
```json
{
  "success": true,
  "data": {
    "report_id": "550e8400-e29b-41d4-a716-446655440030",
    "format": "pdf",
    "file_path": "/reports/SNT-2026-000042_20261213_103500.pdf",
    "file_size": 245760,
    "generated_at": "2026-12-13T10:35:00.000Z"
  }
}
```

### 4.11 GET `/cases/{case_id}/timeline`

**Response (200):**
```json
{
  "success": true,
  "data": [
    {
      "id": "550e8400-e29b-41d4-a716-446655440040",
      "event_type": "case_created",
      "event_title": "Case created",
      "event_description": "Case SNT-2026-000042 created by John Analyst",
      "actor_name": "John Analyst",
      "metadata": {},
      "created_at": "2026-12-13T10:35:00.000Z"
    },
    {
      "id": "550e8400-e29b-41d4-a716-446655440041",
      "event_type": "evidence_added",
      "event_title": "Email evidence added",
      "event_description": "Phishing email submitted for analysis",
      "actor_name": "John Analyst",
      "metadata": {"evidence_id": "550e8400-e29b-41d4-a716-446655440010"},
      "created_at": "2026-12-13T10:35:05.000Z"
    },
    {
      "id": "550e8400-e29b-41d4-a716-446655440042",
      "event_type": "analysis_completed",
      "event_title": "Message analysis completed",
      "event_description": "Phishing detected with 96% confidence",
      "actor_name": "system",
      "metadata": {"module": "message_engine", "prediction": "phishing", "confidence": 0.96},
      "created_at": "2026-12-13T10:35:10.000Z"
    }
  ]
}
```

---

## 5. Graph Exploration Endpoints

### 5.1 GET `/graph/nodes/{node_id}`

**Path Parameters:** `node_id` (format: `{type}_{value}` e.g., `domain_example.com`)

**Response (200):**
```json
{
  "success": true,
  "data": {
    "id": "domain_paypal-verify.xyz",
    "type": "Domain",
    "label": "paypal-verify.xyz",
    "properties": {
      "fqdn": "paypal-verify.xyz",
      "registrable_domain": "paypal-verify.xyz",
      "tld": "xyz",
      "creation_date": "2026-12-10",
      "registrar": "NameCheap",
      "risk_score": 90,
      "risk_level": "high",
      "threat_intel_matches": [
        {"source": "openphish", "confidence": 0.98, "tags": ["phishing"]}
      ]
    },
    "cases": ["SNT-2026-000042", "SNT-2026-000043"]
  }
}
```

### 5.2 GET `/graph/nodes/{node_id}/neighbors`

**Query Parameters:** `depth` (1-3), `relationship_types`, `node_types`, `limit` (default 100)

**Response (200):**
```json
{
  "success": true,
  "data": {
    "nodes": [...],
    "relationships": [...]
  }
}
```

### 5.3 POST `/graph/search`

**Request:**
```json
{
  "query": "paypal",
  "node_types": ["Domain", "URL", "Email", "Indicator"],
  "limit": 20,
  "fuzzy": true
}
```

**Response (200):**
```json
{
  "success": true,
  "data": [
    {
      "id": "domain_paypal-verify.xyz",
      "type": "Domain",
      "label": "paypal-verify.xyz",
      "score": 0.95,
      "properties": {"risk_score": 90, "risk_level": "high"}
    }
  ]
}
```

### 5.4 POST `/graph/path`

**Request:**
```json
{
  "source": "domain_paypal-verify.xyz",
  "target": "domain_another-paypal-fake.xyz",
  "max_depth": 4,
  "relationship_types": ["RESOLVES_TO", "CONNECTED_TO", "ASSOCIATED_WITH"],
  "algorithm": "shortest"  // or "all"
}
```

**Response (200):**
```json
{
  "success": true,
  "data": {
    "paths": [
      {
        "nodes": [...],
        "relationships": [...],
        "length": 3,
        "total_weight": 0.85
      }
    ]
  }
}
```

### 5.5 GET `/graph/clusters`

**Query Parameters:** `algorithm` (louvain/leiden), `min_size`, `min_risk_score`, `limit`

**Response (200):**
```json
{
  "success": true,
  "data": [
    {
      "cluster_id": 0,
      "size": 12,
      "avg_risk_score": 78.5,
      "entity_types": {"Domain": 5, "URL": 4, "IPAddress": 3},
      "top_indicators": ["phishing", "credential_harvesting", "brand_impersonation"],
      "cases": ["SNT-2026-000042", "SNT-2026-000043"],
      "representative_entities": ["domain_paypal-verify.xyz", "domain_paypal-security.xyz"]
    }
  ]
}
```

---

## 6. Threat Intelligence Endpoints

### 6.1 GET `/threat-intel/indicators`

**Query Parameters:** `indicator_type`, `source`, `is_active`, `tags`, `malware_families`, `threat_actors`, `date_from`, `date_to`, pagination

### 6.2 POST `/threat-intel/indicators`

**Request:**
```json
{
  "indicator_type": "domain",
  "value": "new-phishing-site.xyz",
  "source": "manual",
  "confidence": 0.9,
  "severity": "high",
  "labels": ["phishing", "credential_harvesting"],
  "malware_families": [],
  "threat_actors": [],
  "description": "Discovered during investigation SNT-2026-000042",
  "valid_from": "2026-12-13T00:00:00Z",
  "valid_until": "2027-12-13T00:00:00Z"
}
```

### 6.3 POST `/threat-intel/ingest/stix`

**Request:** STIX 2.1 Bundle (multipart/form-data or JSON)

### 6.4 POST `/threat-intel/ingest/taxii`

**Request:**
```json
{
  "collection_id": "collection-uuid",
  "limit": 1000
}
```

---

## 7. Model Management Endpoints

### 7.1 GET `/models`

**Response (200):**
```json
{
  "success": true,
  "data": [
    {
      "module_name": "url_engine",
      "versions": [
        {
          "version": "1.2.0",
          "model_type": "xgboost",
          "stage": "production",
          "metrics": {"precision": 0.94, "recall": 0.91, "f1": 0.92, "pr_auc": 0.96, "roc_auc": 0.98},
          "promoted_at": "2026-12-01T10:00:00Z"
        }
      ]
    }
  ]
}
```

### 7.2 GET `/models/{module_name}/versions`

### 7.3 POST `/models/{module_name}/versions/{version}/promote`

**Request:**
```json
{
  "stage": "production",
  "config": {"threshold": 0.5, "batch_size": 32}
}
```

### 7.4 GET `/models/metrics`

**Query Parameters:** `module_name`, `version`, `days` (default 7)

**Response (200):**
```json
{
  "success": true,
  "data": {
    "module_name": "url_engine",
    "version": "1.2.0",
    "period_days": 7,
    "prediction_count": 15420,
    "prediction_distribution": {
      "benign": 8200,
      "suspicious": 3100,
      "phishing": 3800,
      "malware": 320
    },
    "avg_confidence": 0.87,
    "avg_latency_ms": 45,
    "p95_latency_ms": 120,
    "p99_latency_ms": 280
  }
}
```

### 7.5 GET `/models/drift`

**Query Parameters:** `module_name`, `version`, `days` (default 30)

**Response (200):**
```json
{
  "success": true,
  "data": [
    {
      "module_name": "url_engine",
      "model_version": "1.2.0",
      "drift_type": "feature_drift",
      "feature_name": "domain_age_days",
      "drift_score": 0.15,
      "threshold": 0.1,
      "is_drift_detected": true,
      "reference_period": {"start": "2026-11-01", "end": "2026-11-30"},
      "current_period": {"start": "2026-12-01", "end": "2026-12-13"}
    }
  ]
}
```

---

## 8. System Endpoints

### 8.1 GET `/system/health`

**Response (200):**
```json
{
  "success": true,
  "data": {
    "status": "healthy",
    "version": "1.0.0",
    "uptime_seconds": 86400,
    "checks": {
      "database": "healthy",
      "graph": "healthy",
      "cache": "healthy",
      "mlflow": "healthy",
      "disk_space": "healthy"
    },
    "timestamp": "2026-12-13T10:30:45.123Z"
  }
}
```

### 8.2 GET `/system/metrics`

### 8.3 GET `/system/version`

---

## 9. Admin Endpoints (Admin role required)

### 9.1 GET `/admin/users`

### 9.2 POST `/admin/users`

### 9.3 PATCH `/admin/users/{user_id}`

### 9.4 DELETE `/admin/users/{user_id}`

### 9.5 GET `/admin/audit-logs`

---

## 10. WebSocket Events

### 10.1 Connection
```
WS /ws/analysis/{submission_id}
Authorization: Bearer <token>
```

### 10.2 Analysis Progress Events
```json
{
  "event": "analysis_progress",
  "submission_id": "550e8400-e29b-41d4-a716-446655440001",
  "progress": 45,
  "stage": "ml_inference",
  "message": "Running XGBoost model inference",
  "timestamp": "2026-12-13T10:30:45.100Z"
}
```

```json
{
  "event": "analysis_complete",
  "submission_id": "550e8400-e29b-41d4-a716-446655440001",
  "result": {...},
  "timestamp": "2026-12-13T10:30:45.245Z"
}
```

### 10.3 Case Updates
```
WS /ws/cases/{case_id}
```

```json
{
  "event": "case_updated",
  "case_id": "550e8400-e29b-41d4-a716-446655440020",
  "changes": {"status": "investigating", "assignee_id": "..."},
  "timestamp": "2026-12-13T10:35:00.000Z"
}
```

```json
{
  "event": "note_added",
  "case_id": "550e8400-e29b-41d4-a716-446655440020",
  "note": {...},
  "timestamp": "2026-12-13T10:40:00.000Z"
}
```

---

*End of API Contracts Document*