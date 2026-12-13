# System Architecture
## SENTINEL - AI-Powered Digital Fraud & Threat Intelligence Platform

**Version:** 1.0  
**Date:** 2026-12-13  
**Status:** Draft - Milestone 0

---

## 1. Architectural Overview

SENTINEL follows a **modular monolith** architecture with clear separation of concerns across layers. The system is designed as a single deployable unit with internally decoupled modules that communicate through well-defined interfaces. This approach provides operational simplicity while maintaining architectural flexibility for future decomposition.

### 1.1 High-Level Architecture

```mermaid
graph TB
    subgraph "Client Layer"
        UI[React + TypeScript Frontend]
        WS[WebSocket Client]
    end
    
    subgraph "API Gateway / Application Layer"
        GW[FastAPI Application]
        AUTH[Auth Module]
        INGEST[Evidence Ingestion]
    end
    
    subgraph "Intelligence Layer"
        URL_ENG[URL Intelligence Engine]
        MSG_ENG[Message Intelligence Engine]
        TXN_ENG[Transaction Intelligence Engine]
        GRAPH_ENG[Graph Intelligence Engine]
        RISK_ENG[Risk & Evidence Engine]
        INV_ENG[Investigation Engine]
    end
    
    subgraph "ML Inference Layer"
        MODEL_REG[Model Registry]
        URL_MODEL[URL Models]
        MSG_MODEL[Message Models]
        TXN_MODEL[Transaction Models]
    end
    
    subgraph "Data Layer"
        PG[(PostgreSQL)]
        NEO4J[(Neo4j)]
        REDIS[(Redis)]
        MLFLOW[(MLflow)]
    end
    
    subgraph "Background Processing"
        CELERY[Celery Workers]
        BEAT[Celery Beat]
    end
    
    subgraph "External"
        TI_FEEDS[Threat Intel Feeds]
        EXT_APIS[Enrichment APIs]
    end
    
    UI --> GW
    WS --> GW
    GW --> AUTH
    GW --> INGEST
    INGEST --> URL_ENG
    INGEST --> MSG_ENG
    INGEST --> TXN_ENG
    URL_ENG --> MODEL_REG
    MSG_ENG --> MODEL_REG
    TXN_ENG --> MODEL_REG
    URL_ENG --> GRAPH_ENG
    MSG_ENG --> GRAPH_ENG
    TXN_ENG --> GRAPH_ENG
    GRAPH_ENG --> RISK_ENG
    RISK_ENG --> INV_ENG
    INV_ENG --> GW
    
    URL_ENG --> PG
    MSG_ENG --> PG
    TXN_ENG --> PG
    GRAPH_ENG --> NEO4J
    RISK_ENG --> PG
    INV_ENG --> PG
    AUTH --> PG
    INGEST --> PG
    CELERY --> REDIS
    BEAT --> REDIS
    CELERY --> PG
    CELERY --> NEO4J
    CELERY --> MODEL_REG
    MODEL_REG --> MLFLOW
    CELERY --> TI_FEEDS
    CELERY --> EXT_APIS
```

### 1.2 Layer Responsibilities

| Layer | Responsibility | Technologies |
|-------|---------------|--------------|
| **Presentation** | React SPA, WebSocket real-time updates | React 18, TypeScript, Tailwind CSS, React Flow |
| **API Gateway** | Request routing, auth, validation, rate limiting | FastAPI, Pydantic, Starlette |
| **Application** | Business logic, orchestration, case management | Python, SQLAlchemy, Pydantic |
| **Intelligence** | Core detection, analysis, graph, risk modules | Modular Python packages |
| **ML Inference** | Model loading, prediction, versioning | MLflow, joblib, ONNX Runtime, PyTorch |
| **Data** | Persistence, caching, graph, experiment tracking | PostgreSQL, Neo4j, Redis, MLflow |
| **Background** | Async tasks, scheduling, feed ingestion | Celery, Redis, Celery Beat |

---

## 2. Module Architecture

### 2.1 Intelligence Module Interface Contract

All intelligence modules implement a common interface:

```python
# intelligence/base.py
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any, Dict, List, Optional
from uuid import UUID

@dataclass
class AnalysisRequest:
    """Base request for all analysis types."""
    submission_id: UUID
    raw_input: Dict[str, Any]
    metadata: Dict[str, Any]
    options: Dict[str, Any]

@dataclass
class AnalysisResult:
    """Base result for all analysis types."""
    submission_id: UUID
    module_name: str
    model_version: str
    prediction: Dict[str, Any]
    confidence: float
    indicators: List[Dict[str, Any]]
    evidence: List[Dict[str, Any]]
    processing_time_ms: float
    warnings: List[str]

@dataclass
class GraphEntities:
    """Entities extracted for graph ingestion."""
    nodes: List[Dict[str, Any]]
    relationships: List[Dict[str, Any]]

class IntelligenceModule(ABC):
    """Base class for all intelligence modules."""
    
    @property
    @abstractmethod
    def module_name(self) -> str: ...
    
    @property
    @abstractmethod
    def supported_input_types(self) -> List[str]: ...
    
    @abstractmethod
    async def analyze(self, request: AnalysisRequest) -> AnalysisResult: ...
    
    @abstractmethod
    def extract_graph_entities(self, request: AnalysisRequest, result: AnalysisResult) -> GraphEntities: ...
    
    @abstractmethod
    def get_model_info(self) -> Dict[str, Any]: ...
```

### 2.2 URL Intelligence Engine

```mermaid
graph LR
    subgraph "URL Intelligence Engine"
        PARSE[URL Parser & Normalizer]
        LEXICAL[Lexical Feature Extractor]
        DOMAIN[Domain Analyzer]
        TI_LOOKUP[Threat Intel Lookup]
        ML_PIPE[ML Pipeline]
        EXPLAIN[Explanation Generator]
    end
    
    INPUT[AnalysisRequest] --> PARSE
    PARSE --> LEXICAL
    PARSE --> DOMAIN
    PARSE --> TI_LOOKUP
    LEXICAL --> ML_PIPE
    DOMAIN --> ML_PIPE
    TI_LOOKUP --> ML_PIPE
    ML_PIPE --> EXPLAIN
    EXPLAIN --> OUTPUT[AnalysisResult + GraphEntities]
```

**Components:**
1. **URL Parser & Normalizer**: RFC 3986 compliant parsing, IDN handling, scheme normalization
2. **Lexical Feature Extractor**: Length, entropy, suspicious tokens, char n-grams, digit ratios
3. **Domain Analyzer**: Public suffix extraction, subdomain depth, TLD risk, registrable domain
4. **Threat Intel Lookup**: Cached PhishTank, OpenPhish, URLhaus queries
5. **ML Pipeline**: Feature vector → model ensemble → calibrated probabilities
6. **Explanation Generator**: SHAP values for tree models, attention for neural models

### 2.3 Message Intelligence Engine

```mermaid
graph LR
    subgraph "Message Intelligence Engine"
        PARSE[Email/SMS Parser]
        LINGUISTIC[Linguistic Feature Extractor]
        NER[Named Entity Recognizer]
        URL_EXT[URL Extractor]
        TI_LOOKUP[Threat Intel Lookup]
        ML_PIPE[ML Pipeline]
        EXPLAIN[Explanation Generator]
    end
    
    INPUT[AnalysisRequest] --> PARSE
    PARSE --> LINGUISTIC
    PARSE --> NER
    PARSE --> URL_EXT
    URL_EXT --> TI_LOOKUP
    LINGUISTIC --> ML_PIPE
    NER --> ML_PIPE
    TI_LOOKUP --> ML_PIPE
    ML_PIPE --> EXPLAIN
    EXPLAIN --> OUTPUT[AnalysisResult + GraphEntities]
```

**Components:**
1. **Email/SMS Parser**: Header parsing, MIME handling, body extraction (text/HTML), attachment metadata
2. **Linguistic Feature Extractor**: Urgency keywords, authority terms, fear/reward language, readability scores
3. **NER**: spaCy/Transformers for ORG, PERSON, GPE, MONEY, DATE, PRODUCT
4. **URL Extractor**: Finds all URLs, extracts domains, submits to URL engine
5. **ML Pipeline**: TF-IDF + LR baseline, DistilBERT fine-tuned, ensemble voting
6. **Explanation Generator**: LIME/SHAP for text, attention visualization for BERT

### 2.4 Transaction Intelligence Engine

```mermaid
graph LR
    subgraph "Transaction Intelligence Engine"
        PARSE[Transaction Parser]
        TEMPORAL[Temporal Feature Engineer]
        BEHAVIORAL[Behavioral Feature Engineer]
        AGG[Aggregation Engine]
        ML_PIPE[ML Pipeline]
        EXPLAIN[Explanation Generator]
    end
    
    INPUT[AnalysisRequest] --> PARSE
    PARSE --> TEMPORAL
    PARSE --> BEHAVIORAL
    TEMPORAL --> AGG
    BEHAVIORAL --> AGG
    AGG --> ML_PIPE
    ML_PIPE --> EXPLAIN
    EXPLAIN --> OUTPUT[AnalysisResult + GraphEntities]
```

**Components:**
1. **Transaction Parser**: Normalizes amount, currency, timestamp, merchant, category, counterparty
2. **Temporal Features**: Velocity (txns/hour), periodicity (FFT), circadian patterns, time-since-last
3. **Behavioral Features**: Merchant diversity, amount z-score (rolling), category deviation, geo distance
4. **Aggregation Engine**: Rolling windows (1h, 24h, 7d, 30d), account-level profiles
5. **ML Pipeline**: Isolation Forest (unsupervised), XGBoost (supervised), Autoencoder (reconstruction error)
6. **Explanation Generator**: Feature importance, counterfactual examples

### 2.5 Graph Intelligence Engine

```mermaid
graph TB
    subgraph "Graph Intelligence Engine"
        INGEST[Entity Ingestion]
        NORM[Entity Normalization]
        RESOLVE[Entity Resolution]
        NEO4J_WRITER[Neo4j Writer]
        NETWORKX[NetworkX Analytics]
        QUERY_API[Cypher Query API]
        CLUSTER[Cluster Detection]
        ANOMALY[Graph Anomaly Detection]
        PATH[Path Exploration]
    end
    
    MODULES[Intelligence Modules] --> INGEST
    INGEST --> NORM
    NORM --> RESOLVE
    RESOLVE --> NEO4J_WRITER
    NEO4J_WRITER --> NETWORKX
    NEO4J_WRITER --> QUERY_API
    NETWORKX --> CLUSTER
    NETWORKX --> ANOMALY
    QUERY_API --> PATH
    CLUSTER --> GRAPH_RESULTS[Graph Analysis Results]
    ANOMALY --> GRAPH_RESULTS
    PATH --> GRAPH_RESULTS
```

**Components:**
1. **Entity Ingestion**: Receives GraphEntities from all modules
2. **Entity Normalization**: Canonical representation (lowercase domains, defanged URLs, standardized IPs)
3. **Entity Resolution**: Fuzzy matching, same-as detection, merge policies
4. **Neo4j Writer**: Batched Cypher MERGE operations with transaction support
5. **NetworkX Analytics**: Offline batch algorithms (community, centrality, components)
6. **Cypher Query API**: Real-time neighborhood expansion, path finding
7. **Cluster Detection**: Louvain/Leiden community detection, suspicious cluster scoring
8. **Graph Anomaly Detection**: Structural holes, bridge nodes, ego-network anomalies
9. **Path Exploration**: Shortest path, all simple paths (bounded), investigation trails

### 2.6 Risk & Evidence Intelligence Engine

```mermaid
graph LR
    subgraph "Risk & Evidence Engine"
        COLLECT[Evidence Collector]
        CATEGORIZE[Evidence Categorizer]
        WEIGHT[Evidence Weighter]
        CALIBRATE[Confidence Calibrator]
        AGGREGATE[Risk Aggregator]
        EXPLAIN[Risk Explainer]
    end
    
    MODULE_RESULTS[Module Results] --> COLLECT
    GRAPH_RESULTS[Graph Results] --> COLLECT
    TI_MATCHES[Threat Intel Matches] --> COLLECT
    COLLECT --> CATEGORIZE
    CATEGORIZE --> WEIGHT
    WEIGHT --> CALIBRATE
    CALIBRATE --> AGGREGATE
    AGGREGATE --> EXPLAIN
    EXPLAIN --> RISK_ASSESSMENT[Risk Assessment]
```

**Evidence Categories:**
| Category | Sources | Weight Baseline |
|----------|---------|-----------------|
| **Model Predictions** | URL, Message, Transaction models | 0.35 |
| **Threat Intelligence** | PhishTank, OpenPhish, URLhaus, STIX | 0.25 |
| **Graph Relationships** | Shared indicators, cluster membership, centrality | 0.20 |
| **Behavioral Anomalies** | Velocity, deviation, peer comparison | 0.15 |
| **Analyst Feedback** | Historical FP/FN, manual overrides | 0.05 |

**Aggregation Formula:**
```
risk_score = Σ(category_weight × category_score × confidence_factor × freshness_factor)
uncertainty = 1 - (evidence_coverage × source_reliability × model_calibration)
```

### 2.7 Investigation Engine

```mermaid
graph TB
    subgraph "Investigation Engine"
        CASE_MGR[Case Manager]
        EVIDENCE[Evidence Store]
        TIMELINE[Timeline Manager]
        GRAPH_LINK[Graph Linker]
        NOTES[Notes Manager]
        REPORT[Report Generator]
        AUDIT[Audit Logger]
        FEEDBACK[Feedback Collector]
    end
    
    API[API Layer] --> CASE_MGR
    CASE_MGR --> EVIDENCE
    CASE_MGR --> TIMELINE
    CASE_MGR --> GRAPH_LINK
    CASE_MGR --> NOTES
    CASE_MGR --> REPORT
    CASE_MGR --> AUDIT
    CASE_MGR --> FEEDBACK
    RISK_ENG[Risk Engine] --> CASE_MGR
    GRAPH_ENG[Graph Engine] --> GRAPH_LINK
```

---

## 3. Data Architecture

### 3.1 PostgreSQL Schema Overview

```mermaid
erDiagram
    USERS ||--o{ CASES : creates
    USERS ||--o{ CASES : assigns
    USERS ||--o{ ANALYST_NOTES : writes
    USERS ||--o{ AUDIT_EVENTS : generates
    USERS {
        uuid id PK
        string email UK
        string password_hash
        string full_name
        string role
        boolean is_active
        timestamp created_at
        timestamp last_login
    }
    
    CASES ||--o{ EVIDENCE : contains
    CASES ||--o{ ANALYSIS_RESULTS : has
    CASES ||--o{ ANALYST_NOTES : has
    CASES ||--o{ CASE_GRAPH_ENTITIES : links
    CASES ||--o{ REPORTS : generates
    CASES {
        uuid id PK
        string case_number UK
        uuid creator_id FK
        uuid assignee_id FK
        string status
        string risk_level
        jsonb risk_assessment
        timestamp created_at
        timestamp updated_at
        timestamp closed_at
    }
    
    EVIDENCE ||--o{ ANALYSIS_RESULTS : analyzed_by
    EVIDENCE {
        uuid id PK
        uuid case_id FK
        string evidence_type
        jsonb raw_content
        jsonb normalized_content
        string source
        jsonb provenance
        timestamp submitted_at
        uuid submitted_by FK
    }
    
    ANALYSIS_RESULTS {
        uuid id PK
        uuid evidence_id FK
        string module_name
        string model_version
        jsonb prediction
        float confidence
        jsonb indicators
        jsonb evidence
        integer processing_time_ms
        timestamp analyzed_at
    }
    
    THREAT_INDICATORS {
        uuid id PK
        string indicator_type
        string value
        string source
        jsonb stix_object
        float confidence
        timestamp first_seen
        timestamp last_seen
        timestamp expires_at
        boolean is_active
    }
    
    MODEL_VERSIONS {
        uuid id PK
        string module_name
        string version
        string model_type
        jsonb hyperparameters
        jsonb metrics
        string mlflow_run_id
        string stage
        timestamp created_at
        timestamp promoted_at
    }
    
    ANALYST_NOTES {
        uuid id PK
        uuid case_id FK
        uuid author_id FK
        string content
        jsonb metadata
        timestamp created_at
    }
    
    CASE_GRAPH_ENTITIES {
        uuid id PK
        uuid case_id FK
        string entity_type
        string entity_value
        jsonb properties
        timestamp linked_at
    }
    
    REPORTS {
        uuid id PK
        uuid case_id FK
        uuid generated_by FK
        string format
        string file_path
        jsonb content_hash
        timestamp generated_at
    }
    
    AUDIT_EVENTS {
        uuid id PK
        uuid user_id FK
        string action
        string resource_type
        uuid resource_id
        jsonb old_values
        jsonb new_values
        string ip_address
        string user_agent
        timestamp created_at
    }
    
    PREDICTION_LOGS {
        uuid id PK
        uuid analysis_result_id FK
        string module_name
        string model_version
        jsonb input_features
        jsonb prediction
        float latency_ms
        timestamp created_at
    }
```

### 3.2 Neo4j Graph Schema

```mermaid
graph TB
    subgraph "Node Types"
        EMAIL[Email]
        URL[URL]
        DOMAIN[Domain]
        IP[IP Address]
        FILEHASH[File Hash]
        ACCOUNT[Account]
        TXN[Transaction]
        INDICATOR[Threat Indicator]
        CASE[Investigation Case]
        MALWARE[Malware]
        ACTOR[Threat Actor]
        CAMPAIGN[Campaign]
    end
    
    subgraph "Relationship Types"
        CONTAINS[CONTAINS]
        RESOLVES_TO[RESOLVES_TO]
        CONNECTED_TO[CONNECTED_TO]
        OBSERVED_IN[OBSERVED_IN]
        TRANSFERS_TO[TRANSFERS_TO]
        ASSOCIATED_WITH[ASSOCIATED_WITH]
        INDICATES[INDICATES]
        ATTRIBUTED_TO[ATTRIBUTED_TO]
        PART_OF[PART_OF]
    end
    
    EMAIL -->|CONTAINS| URL
    EMAIL -->|CONTAINS| INDICATOR
    URL -->|RESOLVES_TO| DOMAIN
    URL -->|RESOLVES_TO| IP
    DOMAIN -->|RESOLVES_TO| IP
    IP -->|CONNECTED_TO| IP
    ACCOUNT -->|TRANSFERS_TO| ACCOUNT
    ACCOUNT -->|OBSERVED_IN| CASE
    TXN -->|OBSERVED_IN| CASE
    INDICATOR -->|INDICATES| MALWARE
    INDICATOR -->|INDICATES| ACTOR
    INDICATOR -->|INDICATES| CAMPAIGN
    MALWARE -->|ATTRIBUTED_TO| ACTOR
    ACTOR -->|PART_OF| CAMPAIGN
    CASE -->|OBSERVED_IN| EMAIL
    CASE -->|OBSERVED_IN| URL
    CASE -->|OBSERVED_IN| TXN
```

**Node Properties:**
| Node | Key Properties |
|------|----------------|
| Email | message_id, subject, from_addr, to_addrs, date, has_attachments |
| URL | url, normalized_url, domain, path, query_params, risk_score |
| Domain | fqdn, registrable_domain, tld, creation_date, registrar, risk_score |
| IP | address, version, asn, country, is_private, risk_score |
| FileHash | hash_type, value, malware_family, first_seen |
| Account | account_id, type, institution, risk_profile |
| Transaction | txn_id, amount, currency, timestamp, merchant, category |
| Indicator | indicator_type, value, source, confidence, stix_id |
| Case | case_number, status, risk_level, created_at |

**Relationship Properties:**
| Relationship | Properties |
|--------------|------------|
| CONTAINS | position, context |
| RESOLVES_TO | resolution_type, timestamp, ttl |
| CONNECTED_TO | connection_type, strength, first_seen, last_seen |
| OBSERVED_IN | observation_time, source_module, confidence |
| TRANSFERS_TO | amount, currency, timestamp, txn_type |
| ASSOCIATED_WITH | association_type, confidence, evidence_refs |

---

## 4. API Architecture

### 4.1 REST API Structure

```
/api/v1/
├── auth/
│   ├── POST   /login
│   ├── POST   /register
│   ├── POST   /refresh
│   ├── POST   /logout
│   └── GET    /me
├── analyze/
│   ├── POST   /url
│   ├── POST   /message
│   └── POST   /transaction
├── cases/
│   ├── POST   /
│   ├── GET    /
│   ├── GET    /{case_id}
│   ├── PATCH  /{case_id}
│   ├── DELETE /{case_id}
│   ├── GET    /{case_id}/graph
│   ├── POST   /{case_id}/evidence
│   ├── GET    /{case_id}/evidence
│   ├── POST   /{case_id}/notes
│   ├── GET    /{case_id}/notes
│   ├── POST   /{case_id}/report
│   └── GET    /{case_id}/timeline
├── graph/
│   ├── GET    /nodes/{node_id}
│   ├── GET    /nodes/{node_id}/neighbors
│   ├── POST   /search
│   ├── POST   /path
│   └── GET    /clusters
├── threat-intel/
│   ├── GET    /indicators
│   ├── POST   /indicators
│   ├── GET    /indicators/{id}
│   ├── POST   /ingest/stix
│   └── POST   /ingest/taxii
├── models/
│   ├── GET    /
│   ├── GET    /{module_name}/versions
│   ├── POST   /{module_name}/versions/{version}/promote
│   ├── GET    /metrics
│   └── GET    /drift
├── system/
│   ├── GET    /health
│   ├── GET    /metrics
│   └── GET    /version
└── admin/
    ├── GET    /users
    ├── POST   /users
    ├── PATCH  /users/{id}
    ├── DELETE /users/{id}
    └── GET    /audit-logs
```

### 4.2 WebSocket Endpoints

```
/ws/
├── /analysis/{submission_id}    # Real-time analysis progress
├── /cases/{case_id}             # Case updates (notes, status, evidence)
├── /dashboard                   # Live dashboard metrics
└── /notifications               # User notifications
```

### 4.3 Request/Response Patterns

**Standard Response Envelope:**
```json
{
  "success": true,
  "data": {},
  "meta": {
    "request_id": "uuid",
    "timestamp": "ISO8601",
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
    "message": "Human-readable message",
    "details": {}
  },
  "meta": {
    "request_id": "uuid",
    "timestamp": "ISO8601"
  }
}
```

**Pagination:**
```json
{
  "data": [...],
  "pagination": {
    "page": 1,
    "page_size": 20,
    "total_items": 150,
    "total_pages": 8
  }
}
```

---

## 5. Background Processing Architecture

### 5.1 Celery Task Categories

| Queue | Tasks | Concurrency | Priority |
|-------|-------|-------------|----------|
| `analysis` | URL, message, transaction analysis | 4 workers | High |
| `graph` | Entity ingestion, resolution, analytics | 2 workers | Medium |
| `threat_intel` | Feed polling, STIX/TAXII ingestion | 1 worker | Low |
| `ml_training` | Model training, evaluation | 1 worker (GPU) | Low |
| `reporting` | PDF generation, scheduled reports | 2 workers | Medium |
| `maintenance` | Cleanup, drift checks, backups | 1 worker | Low |

### 5.2 Scheduled Tasks (Celery Beat)

| Schedule | Task | Purpose |
|----------|------|---------|
| Every 15 min | `poll_phishtank` | Fetch latest PhishTank feed |
| Every 30 min | `poll_openphish` | Fetch latest OpenPhish feed |
| Every 1 hour | `poll_urlhaus` | Fetch latest URLhaus feed |
| Every 6 hours | `ingest_stix_feeds` | Pull configured STIX/TAXII feeds |
| Daily 02:00 | `compute_graph_analytics` | Run NetworkX batch algorithms |
| Daily 03:00 | `check_data_drift` | Evidently drift detection |
| Daily 04:00 | `cleanup_expired_indicators` | TTL expiration for threat intel |
| Weekly Mon 01:00 | `retrain_models_check` | Check if retraining criteria met |

---

## 6. Security Architecture

### 6.1 Authentication Flow

```mermaid
sequenceDiagram
    participant Client
    participant API
    participant Redis
    
    Client->>API: POST /auth/login {email, password}
    API->>API: Verify Argon2id hash
    API->>API: Generate JWT access (15m) + refresh (7d) tokens
    API->>Redis: Store refresh token hash + metadata
    API-->>Client: {access_token, refresh_token, user}
    
    Client->>API: GET /api/v1/cases (Authorization: Bearer <access>)
    API->>API: Validate JWT signature, expiry, claims
    API-->>Client: 200 OK
    
    Client->>API: POST /auth/refresh {refresh_token}
    API->>Redis: Verify refresh token hash, not revoked
    API->>API: Issue new access + refresh (rotation)
    API->>Redis: Store new refresh, revoke old
    API-->>Client: {access_token, refresh_token}
```

### 6.2 SSRF Protection for URL Analysis

```python
# backend/app/security/ssrf.py
from ipaddress import ip_address, IPv4Network, IPv6Network
from urllib.parse import urlparse
from typing import Set

BLOCKED_NETWORKS: Set[IPv4Network | IPv6Network] = {
    IPv4Network("10.0.0.0/8"),
    IPv4Network("172.16.0.0/12"),
    IPv4Network("192.168.0.0/16"),
    IPv4Network("127.0.0.0/8"),
    IPv4Network("169.254.0.0/16"),
    IPv4Network("0.0.0.0/8"),
    IPv4Network("224.0.0.0/4"),
    IPv4Network("240.0.0.0/4"),
    IPv6Network("::1/128"),
    IPv6Network("fe80::/10"),
    IPv6Network("fc00::/7"),
}

ALLOWED_SCHEMES = {"http", "https"}

def validate_url_safety(url: str) -> tuple[bool, str]:
    """Validate URL against SSRF vectors."""
    parsed = urlparse(url)
    
    if parsed.scheme not in ALLOWED_SCHEMES:
        return False, f"Scheme {parsed.scheme} not allowed"
    
    hostname = parsed.hostname
    if not hostname:
        return False, "No hostname"
    
    # Resolve and check IP
    try:
        ip = ip_address(hostname)
    except ValueError:
        # Hostname - resolve in controlled environment
        return True, "Hostname requires controlled resolution"
    
    for network in BLOCKED_NETWORKS:
        if ip in network:
            return False, f"Blocked network: {network}"
    
    return True, "OK"
```

### 6.3 Rate Limiting Strategy

| Scope | Limit | Window | Burst |
|-------|-------|--------|-------|
| Anonymous IP | 20 req | 1 minute | 30 |
| Authenticated User | 100 req | 1 minute | 150 |
| Analysis Endpoints | 10 req | 1 minute | 15 |
| Auth Endpoints | 5 req | 1 minute | 10 |
| Graph Queries | 30 req | 1 minute | 50 |

Implemented via FastAPI middleware with Redis-backed sliding window.

---

## 7. Deployment Architecture

### 7.1 Local Development (Docker Compose)

```mermaid
graph TB
    subgraph "Docker Compose Stack"
        FRONTEND[Frontend:3000]
        BACKEND[Backend:8000]
        POSTGRES[PostgreSQL:5432]
        NEO4J[Neo4j:7474/7687]
        REDIS[Redis:6379]
        MLFLOW[MLflow:5000]
        CELERY_WORKER[Celery Workers]
        CELERY_BEAT[Celery Beat]
    end
    
    DEV[Developer] --> FRONTEND
    DEV --> BACKEND
    FRONTEND --> BACKEND
    BACKEND --> POSTGRES
    BACKEND --> NEO4J
    BACKEND --> REDIS
    BACKEND --> MLFLOW
    CELERY_WORKER --> REDIS
    CELERY_WORKER --> POSTGRES
    CELERY_WORKER --> NEO4J
    CELERY_BEAT --> REDIS
```

### 7.2 Production Deployment (Cloud)

```mermaid
graph TB
    subgraph "Cloud Infrastructure"
        CDN[CDN / WAF]
        LB[Load Balancer]
        
        subgraph "Backend Cluster"
            API1[API Pod 1]
            API2[API Pod 2]
            API3[API Pod N]
        end
        
        subgraph "Worker Pool"
            WORKER1[Analysis Workers]
            WORKER2[Graph Workers]
            WORKER3[ML Training]
        end
        
        PG_PRIMARY[(PostgreSQL Primary)]
        PG_REPLICA[(PostgreSQL Replica)]
        NEO4J_CLUSTER[(Neo4j Cluster)]
        REDIS_CLUSTER[(Redis Cluster)]
        MLFLOW_SERVER[MLflow Server]
        OBJECT_STORE[Object Storage]
    end
    
    USER[Users] --> CDN
    CDN --> LB
    LB --> API1
    LB --> API2
    LB --> API3
    API1 --> PG_PRIMARY
    API1 --> NEO4J_CLUSTER
    API1 --> REDIS_CLUSTER
    WORKER1 --> REDIS_CLUSTER
    WORKER1 --> PG_PRIMARY
    WORKER1 --> NEO4J_CLUSTER
    WORKER3 --> MLFLOW_SERVER
    MLFLOW_SERVER --> OBJECT_STORE
```

---

## 8. Observability Architecture

### 8.1 Metrics Collection

| Component | Metrics | Tool |
|-----------|---------|------|
| API | Request rate, latency, error rate, active connections | Prometheus + Grafana |
| Workers | Queue depth, task duration, success/failure rate | Prometheus + Grafana |
| Database | Connections, query latency, cache hit ratio | Prometheus + Grafana |
| ML Models | Prediction latency, distribution, drift scores | MLflow + Evidently |
| System | CPU, memory, disk, network | Node Exporter |

### 8.2 Logging Strategy

```json
{
  "timestamp": "2026-12-13T10:30:45.123Z",
  "level": "INFO",
  "logger": "app.analysis.url",
  "message": "URL analysis completed",
  "context": {
    "request_id": "uuid",
    "user_id": "uuid",
    "submission_id": "uuid",
    "module": "url_engine",
    "model_version": "1.2.0",
    "processing_time_ms": 245,
    "prediction": "phishing",
    "confidence": 0.92
  }
}
```

### 8.3 Distributed Tracing

- OpenTelemetry instrumentation on FastAPI, SQLAlchemy, Neo4j driver, Celery
- Trace context propagated via headers
- Jaeger/Grafana Tempo for trace storage and visualization

---

## 9. Technology Decisions (ADR Index)

| ADR | Title | Status |
|-----|-------|--------|
| ADR-001 | Modular Monolith over Microservices | Accepted |
| ADR-002 | FastAPI for API Layer | Accepted |
| ADR-003 | PostgreSQL + Neo4j Polyglot Persistence | Accepted |
| ADR-004 | Celery + Redis for Background Processing | Accepted |
| ADR-005 | MLflow for Experiment Tracking | Accepted |
| ADR-006 | React + TypeScript + Tailwind for Frontend | Accepted |
| ADR-007 | Argon2id for Password Hashing | Accepted |
| ADR-008 | JWT with Refresh Token Rotation | Accepted |
| ADR-009 | STIX 2.1 for Threat Intelligence | Accepted |
| ADR-010 | Docker Compose for Local Dev | Accepted |

*Full ADRs in `docs/architecture/adrs/`*

---

## 10. Interface Contracts Summary

### 10.1 Module-to-Module Contracts

| Producer | Consumer | Contract |
|----------|----------|----------|
| URL Engine | Graph Engine | `GraphEntities(nodes=[URL, Domain, IP], relationships=[RESOLVES_TO, CONTAINS])` |
| Message Engine | Graph Engine | `GraphEntities(nodes=[Email, URL, Indicator], relationships=[CONTAINS, OBSERVED_IN])` |
| Transaction Engine | Graph Engine | `GraphEntities(nodes=[Transaction, Account], relationships=[TRANSFERS_TO, OBSERVED_IN])` |
| All Modules | Risk Engine | `AnalysisResult(prediction, confidence, indicators, evidence)` |
| Graph Engine | Risk Engine | `GraphAnalysisResult(clusters, centrality, anomalies, paths)` |
| Risk Engine | Investigation Engine | `RiskAssessment(score, level, factors, uncertainty, evidence_summary)` |

### 10.2 External Integration Contracts

| Integration | Protocol | Format | Frequency |
|-------------|----------|--------|-----------|
| PhishTank | HTTPS | CSV/JSON | 15 min |
| OpenPhish | HTTPS | JSON | 30 min |
| URLhaus | HTTPS | JSON/CSV | 1 hour |
| STIX/TAXII | HTTPS | STIX 2.1 JSON | 6 hours |
| VirusTotal | HTTPS | JSON | On-demand |
| AbuseIPDB | HTTPS | JSON | On-demand |

---

*End of Architecture Document*