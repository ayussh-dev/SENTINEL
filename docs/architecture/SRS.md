# Software Requirements Specification (SRS)
## SENTINEL - AI-Powered Digital Fraud & Threat Intelligence Platform

**Version:** 1.0  
**Date:** 2026-12-13  
**Status:** Draft - Milestone 0  
**Classification:** Internal - Development

---

## 1. Introduction

### 1.1 Purpose
This document specifies the functional and non-functional requirements for SENTINEL, an AI-powered digital fraud and threat intelligence platform designed to analyze suspicious digital activity, detect potential fraud and cybersecurity threats, connect related evidence, investigate suspicious entities, and generate explainable intelligence reports.

### 1.2 Scope
SENTINEL is a comprehensive platform combining:
- Machine Learning for URL, message, and transaction analysis
- Natural Language Processing for phishing and social engineering detection
- Graph Intelligence for entity relationship discovery
- Risk aggregation with evidence-backed assessments
- Investigation case management and reporting

### 1.3 Definitions and Acronyms
| Term | Definition |
|------|------------|
| SENTINEL | AI-Powered Digital Fraud & Threat Intelligence Platform |
| IOC | Indicator of Compromise |
| STIX | Structured Threat Information Expression |
| TAXII | Trusted Automated eXchange of Indicator Information |
| ML | Machine Learning |
| NLP | Natural Language Processing |
| GNN | Graph Neural Network |
| SSRF | Server-Side Request Forgery |
| RBAC | Role-Based Access Control |
| JWT | JSON Web Token |
| PR-AUC | Precision-Recall Area Under Curve |
| ROC-AUC | Receiver Operating Characteristic Area Under Curve |

### 1.4 References
- STIX 2.1 Specification (OASIS)
- TAXII 2.1 Specification (OASIS)
- OWASP Top 10 2021
- NIST Cybersecurity Framework
- MITRE ATT&CK Framework

---

## 2. Functional Requirements

### 2.1 Core Intelligence Modules

#### FR-01: URL Intelligence Engine
| ID | Requirement | Priority |
|----|-------------|----------|
| FR-01.1 | Parse and normalize submitted URLs (scheme, domain, path, query, fragment) | Must |
| FR-01.2 | Extract lexical features: URL length, character entropy, suspicious tokens, subdomain count, IP-based detection | Must |
| FR-01.3 | Perform domain analysis: registrable domain extraction, subdomain enumeration, TLD analysis | Must |
| FR-01.4 | Integrate threat intelligence sources (PhishTank, OpenPhish, URLhaus) for reputation lookup | Must |
| FR-01.5 | Implement ML classification pipeline: Logistic Regression, Random Forest, XGBoost/LightGBM, Character-level CNN | Must |
| FR-01.6 | Provide prediction probabilities with confidence intervals and detected indicator explanations | Must |
| FR-01.7 | Support controlled redirect analysis with timeout, redirect limit, and response size limits | Should |
| FR-01.8 | Extract SSL/TLS certificate information where safely available | Could |

#### FR-02: Message Intelligence Engine
| ID | Requirement | Priority |
|----|-------------|----------|
| FR-02.1 | Parse email headers, body (text/HTML), and extract embedded URLs, attachments metadata | Must |
| FR-02.2 | Detect phishing language patterns: urgency, authority impersonation, fear appeals, reward lures | Must |
| FR-02.3 | Identify social engineering indicators: credential harvesting, financial manipulation, brand impersonation | Must |
| FR-02.4 | Perform Named Entity Recognition (organizations, persons, locations, monetary values, dates) | Must |
| FR-02.5 | Implement ML classification: TF-IDF + Logistic Regression, n-gram models, DistilBERT | Must |
| FR-02.6 | Provide evidence-based explanations highlighting contributing text spans and indicators | Must |
| FR-02.7 | Support SMS/text message analysis with carrier metadata where available | Should |

#### FR-03: Transaction Anomaly Intelligence
| ID | Requirement | Priority |
|----|-------------|----------|
| FR-03.1 | Accept structured transaction records (amount, timestamp, merchant, category, account, counterparty) | Must |
| FR-03.2 | Engineer temporal features: velocity, periodicity, time-since-last-transaction, circadian patterns | Must |
| FR-03.3 | Engineer behavioral features: merchant diversity, amount z-scores, category deviation, geographical anomalies | Must |
| FR-03.4 | Implement anomaly detection: Isolation Forest, Local Outlier Factor, XGBoost supervised, Autoencoders | Must |
| FR-03.5 | Maintain separate evaluation pipeline from phishing models - no score mixing | Must |
| FR-03.6 | Support IEEE-CIS and BAF dataset schemas with extensible parser framework | Should |

#### FR-04: Graph Intelligence Engine
| ID | Requirement | Priority |
|----|-------------|----------|
| FR-04.1 | Define node types: Email, URL, Domain, IP, FileHash, Account, Transaction, Indicator | Must |
| FR-04.2 | Define relationship types: CONTAINS, RESOLVES_TO, CONNECTED_TO, OBSERVED_IN, TRANSFERS_TO, ASSOCIATED_WITH | Must |
| FR-04.3 | Extract and normalize entities from all intelligence modules into graph | Must |
| FR-04.4 | Implement connected component detection and community detection (Louvain/Leiden) | Must |
| FR-04.5 | Compute centrality metrics: degree, betweenness, closeness, eigenvector, PageRank | Must |
| FR-04.6 | Identify shared-indicator clusters across investigation cases | Must |
| FR-04.7 | Detect graph anomalies: structural holes, bridge nodes, unusual subgraph patterns | Must |
| FR-04.8 | Support investigation path exploration (shortest path, all paths between entities) | Must |
| FR-04.9 | Persist graph in Neo4j with Cypher query API | Must |
| FR-04.10 | Use NetworkX for algorithmic prototyping and batch analytics | Should |
| FR-04.11 | Experiment with GNNs only when labeled graph data and evaluation justify | Could |

#### FR-05: Risk and Evidence Intelligence Engine
| ID | Requirement | Priority |
|----|-------------|----------|
| FR-05.1 | Aggregate evidence from all modules maintaining separate evidence categories | Must |
| FR-05.2 | Weight evidence by: source reliability, model confidence/calibration, evidence freshness | Must |
| FR-05.3 | Implement configurable risk scoring with explainable factor breakdown | Must |
| FR-05.4 | Never average model probabilities directly - use calibrated, weighted aggregation | Must |
| FR-05.5 | Clearly communicate uncertainty: confidence intervals, evidence gaps, model limitations | Must |
| FR-05.6 | Support analyst override and feedback loop for continuous calibration | Should |

#### FR-06: Investigation and Reporting Engine
| ID | Requirement | Priority |
|----|-------------|----------|
| FR-06.1 | Create investigation cases with unique IDs, timestamps, submitter, initial evidence | Must |
| FR-06.2 | Store all evidence with provenance: source, collection time, chain of custody | Must |
| FR-06.3 | Maintain investigation timeline with automated and analyst events | Must |
| FR-06.4 | Track related entities and graph exploration history per case | Must |
| FR-06.5 | Support analyst notes, tags, case status (open, triage, investigating, closed, false-positive) | Must |
| FR-06.6 | Generate PDF and JSON reports with: summary, evidence, detections, indicators, graph, model explanations, TI references, recommendations, decisions, limitations | Must |
| FR-06.7 | Implement audit history for all case modifications | Must |
| FR-06.8 | Support false-positive feedback with analyst reasoning for model retraining | Should |

---

### 2.2 Platform Capabilities

#### FR-07: Evidence Ingestion and Normalization
| ID | Requirement | Priority |
|----|-------------|----------|
| FR-07.1 | REST API endpoints for URL, message, transaction submission | Must |
| FR-07.2 | Batch ingestion API for threat intelligence feeds (STIX/TAXII) | Should |
| FR-07.3 | File upload with validation, sanitization, and malware scanning | Should |
| FR-07.4 | Input validation and schema enforcement for all ingestion paths | Must |

#### FR-08: Authentication and Authorization
| ID | Requirement | Priority |
|----|-------------|----------|
| FR-08.1 | JWT-based authentication with access/refresh token rotation | Must |
| FR-08.2 | Argon2id password hashing with configurable work factors | Must |
| FR-08.3 | RBAC: Admin, Analyst, Viewer roles with granular permissions | Must |
| FR-08.4 | Session management with concurrent session limits | Should |
| FR-08.5 | MFA support (TOTP) | Could |

#### FR-09: Threat Intelligence Integration
| ID | Requirement | Priority |
|----|-------------|----------|
| FR-09.1 | Ingest STIX 2.1 objects: Indicators, Malware, ThreatActor, Campaign, Relationship | Must |
| FR-09.2 | Scheduled polling of OpenPhish, PhishTank, URLhaus feeds | Must |
| FR-09.3 | TAXII 2.1 client for structured threat intelligence collection | Should |
| FR-09.4 | Internal threat indicator database with TTL-based expiration | Must |
| FR-09.5 | Enrichment API for external lookups (VirusTotal, AbuseIPDB, etc.) | Could |

#### FR-10: Model Management and MLOps
| ID | Requirement | Priority |
|----|-------------|----------|
| FR-10.1 | MLflow experiment tracking for all training runs | Must |
| FR-10.2 | Model versioning with semantic versioning (MAJOR.MINOR.PATCH) | Must |
| FR-10.3 | Model registry with staging (dev, staging, production) | Must |
| FR-10.4 | Reproducible training pipelines with pinned dependencies | Must |
| FR-10.5 | Prediction logging for drift monitoring | Must |
| FR-10.6 | Data drift detection (Evidently) on input feature distributions | Must |
| FR-10.7 | Model performance monitoring with automated alerts | Should |
| FR-10.8 | One-click model rollback capability | Must |

---

### 2.3 User Interface Requirements

#### FR-11: Security Dashboard
| ID | Requirement | Priority |
|----|-------------|----------|
| FR-11.1 | Real-time metrics: events analyzed, active investigations, high-risk alerts, threat categories | Must |
| FR-11.2 | Detection trends over time (configurable windows) | Must |
| FR-11.3 | Investigation activity feed | Must |
| FR-11.4 | Connected threat cluster summary from graph | Must |
| FR-11.5 | All metrics from live backend data - no hardcoded values | Must |

#### FR-12: Threat Scanner
| ID | Requirement | Priority |
|----|-------------|----------|
| FR-12.1 | Unified submission form for URLs, messages, transactions | Must |
| FR-12.2 | Real-time analysis progress with WebSocket updates | Must |
| FR-12.3 | Detailed results view with evidence breakdown | Must |
| FR-12.4 | One-click "Create Investigation Case" from results | Must |

#### FR-13: Graph Explorer
| ID | Requirement | Priority |
|----|-------------|----------|
| FR-13.1 | Interactive force-directed graph visualization (React Flow/Cytoscape.js) | Must |
| FR-13.2 | Expandable/collapsible nodes with lazy loading | Must |
| FR-13.3 | Relationship type filtering and edge styling | Must |
| FR-13.4 | Entity search with type-ahead and fuzzy matching | Must |
| FR-13.5 | Node detail panel with properties, connected cases, threat intel | Must |
| FR-13.6 | Investigation context overlay (highlight case-related subgraph) | Must |

#### FR-14: Investigation Workspace
| ID | Requirement | Priority |
|----|-------------|----------|
| FR-14.1 | Case header: ID, status, risk score, assignee, timestamps | Must |
| FR-14.2 | Evidence tab: submitted items, analysis results, provenance | Must |
| FR-14.3 | Timeline tab: chronological event stream with filters | Must |
| FR-14.4 | Graph tab: embedded Graph Explorer scoped to case | Must |
| FR-14.5 | Notes tab: rich-text analyst notes with mentions, tags | Must |
| FR-14.6 | Risk assessment panel with factor breakdown | Must |
| FR-14.7 | Report generation (PDF/JSON) with customization options | Must |

#### FR-15: Model Monitoring
| ID | Requirement | Priority |
|----|-------------|----------|
| FR-15.1 | Model version registry with deployment status | Must |
| FR-15.2 | Evaluation metrics dashboard (Precision, Recall, F1, PR-AUC, ROC-AUC) | Must |
| FR-15.3 | Prediction distribution histograms over time | Must |
| FR-15.4 | Data drift indicators with statistical tests (PSI, KS-test) | Must |
| FR-15.5 | Inference latency percentiles (p50, p95, p99) | Must |
| FR-15.6 | Experiment comparison table | Should |

---

## 3. Non-Functional Requirements

### 3.1 Performance
| ID | Requirement | Target |
|----|-------------|--------|
| NFR-01 | URL analysis API latency (p95) | < 500ms |
| NFR-02 | Message analysis API latency (p95) | < 1000ms |
| NFR-03 | Transaction analysis API latency (p95) | < 800ms |
| NFR-04 | Graph query latency (p95, 2-hop neighborhood) | < 300ms |
| NFR-05 | Report generation (PDF, typical case) | < 10s |
| NFR-06 | Concurrent API users | 100+ |
| NFR-07 | ML inference throughput (batch) | 1000+ req/s |

### 3.2 Scalability
| ID | Requirement | Target |
|----|-------------|--------|
| NFR-08 | Horizontal scaling of API workers | Stateless, containerized |
| NFR-09 | Celery worker autoscaling based on queue depth | Supported |
| NFR-10 | PostgreSQL read replicas for analytics queries | Supported |
| NFR-11 | Neo4j clustering for graph scale | Future phase |

### 3.3 Security
| ID | Requirement | Implementation |
|----|-------------|----------------|
| NFR-12 | SSRF protection for URL analysis | Block private/link-local/loopback IPs, allowlist schemes, timeout/redirect limits |
| NFR-13 | Input validation | Pydantic schemas on all endpoints, size limits |
| NFR-14 | Rate limiting | Per-IP and per-user adaptive limits |
| NFR-15 | Audit logging | Immutable append-only log for all mutations |
| NFR-16 | Secrets management | Environment variables, no committed secrets |
| NFR-17 | Dependency scanning | Automated in CI/CD (Snyk/Dependabot) |
| NFR-18 | Database access | Principle of least privilege, parameterized queries |

### 3.4 Reliability
| ID | Requirement | Target |
|----|-------------|--------|
| NFR-19 | API uptime | 99.9% |
| NFR-20 | Graceful degradation | ML model fallback to rules-based |
| NFR-21 | Data durability | PostgreSQL WAL, Neo4j transaction logs |
| NFR-22 | Backup frequency | Daily automated backups, point-in-time recovery |

### 3.5 Maintainability
| ID | Requirement | Standard |
|----|-------------|----------|
| NFR-23 | Code coverage (backend core logic) | ≥ 80% |
| NFR-24 | API documentation | OpenAPI 3.0 auto-generated |
| NFR-25 | Architecture decision records | ADR format in docs/architecture/adrs/ |
| NFR-26 | Dependency updates | Automated weekly PRs |

### 3.6 Usability
| ID | Requirement | Standard |
|----|-------------|----------|
| NFR-27 | Dark-first theme with accessibility | WCAG 2.1 AA |
| NFR-28 | Responsive design | Desktop ≥ 1024px, Tablet ≥ 768px, Mobile ≥ 375px |
| NFR-29 | Keyboard navigation | Full app navigable without mouse |
| NFR-30 | Internationalization | English baseline, i18n-ready structure |

---

## 4. System Constraints

### 4.1 Technical Constraints
- **Hardware**: Development on Windows 11, RTX 4060 (8GB VRAM), 16GB RAM
- **Models**: Must fit inference on 8GB VRAM or use CPU/quantized variants
- **Budget**: Primarily open-source, hosted APIs only where justified
- **Deployment**: Docker Compose for local; cloud VMs for demo

### 4.2 Regulatory and Compliance
- No PII storage without explicit consent
- GDPR-compliant data handling for any user data
- Audit trail for security-relevant actions

### 4.3 Data Constraints
- Use only public/legitimate datasets with verified licenses
- Document all dataset limitations, biases, and preprocessing
- Synthetic data clearly labeled and separated

---

## 5. MVP Definition (Minimum Viable Product)

### 5.1 MVP Scope (Weeks 1-12)

| Module | MVP Features | Deferred to Post-MVP |
|--------|--------------|---------------------|
| **URL Engine** | Lexical features, LR/RF/XGBoost models, PhishTank/OpenPhish lookup, REST API | Redirect analysis, cert info, CNN, URLhaus |
| **Message Engine** | Email parsing, TF-IDF+LR, DistilBERT, NER, explanation | SMS, attachment analysis, brand impersonation ML |
| **Transaction Engine** | Feature engineering, Isolation Forest, XGBoost, IEEE-CIS dataset | Autoencoder, LOF, BAF dataset, real-time streaming |
| **Graph Engine** | Node/rel types, Neo4j persistence, component detection, centrality, basic Cypher API | Community detection, GNN, path exploration UI |
| **Risk Engine** | Weighted aggregation, evidence categories, uncertainty display | Analyst feedback loop, advanced calibration |
| **Investigation** | Case CRUD, evidence storage, timeline, PDF/JSON report | Graph tab, notes rich-text, false-positive workflow |
| **Auth** | JWT, Argon2id, RBAC (Admin/Analyst/Viewer) | MFA, session limits |
| **Threat Intel** | STIX ingestion, scheduled PhishTank/OpenPhish polling | TAXII, VirusTotal enrichment |
| **MLOps** | MLflow tracking, model versioning, registry, drift detection | Auto-rollback, performance alerts |
| **Frontend** | Dashboard, Scanner, Graph Explorer (basic), Investigation list/view | Model Monitoring, Reports UI, Admin panel |

### 5.2 MVP Acceptance Criteria
1. End-to-end flow: Submit URL → Analysis → Create Case → View Case → Generate Report
2. All 3 analysis APIs functional with < 500ms p95 latency
3. Graph shows entities from at least 2 analysis types connected
4. JWT auth protects all endpoints
5. MLflow tracks experiments, model registry promotes to production
6. Docker Compose brings up full stack locally
7. 80% backend test coverage on core logic
8. OpenAPI docs accessible at `/docs`

---

## 6. Future Enhancements (Post-MVP)

### 6.1 Phase 2 (Weeks 13-24)
- Graph community detection, GNN experimentation
- TAXII integration, VirusTotal/AbuseIPDb enrichment
- Advanced model monitoring with alerts
- Rich investigation workspace (notes, graph tab, false-positive workflow)
- Admin panel, user management UI

### 6.2 Phase 3 (Weeks 25-36)
- Real-time transaction streaming (Kafka)
- Multi-tenant architecture
- Collaborative investigation (comments, assignments)
- Advanced reporting (scheduled, templated)
- Mobile-responsive improvements

### 6.3 Research Extensions
- Network traffic analysis (CIC-IDS2017)
- Malware sandbox integration
- LLM-assisted investigation (with strict grounding)
- Federated learning for privacy-preserving model updates

---

## 7. Assumptions and Dependencies

### 7.1 Assumptions
1. Public datasets (PhishTank, OpenPhish, URLhaus, IEEE-CIS) remain accessible
2. Neo4j Aura free tier or self-hosted sufficient for demo scale
3. MLflow local backend sufficient for experiment tracking
4. No regulatory requirement for FIPS/HIPAA/SOC2 in demo phase

### 7.2 External Dependencies
| Dependency | Purpose | Fallback |
|------------|---------|----------|
| PostgreSQL 15+ | Relational data | SQLite for dev only |
| Neo4j 5+ | Graph database | NetworkX in-memory (dev only) |
| Redis 7+ | Cache, Celery broker | In-memory broker (dev only) |
| MLflow 2+ | Experiment tracking | Local file store |
| Hugging Face Hub | Model weights | Local model cache |

---

## 8. Acceptance Criteria Summary

The SENTINEL platform will be considered feature-complete for MVP when:
- [ ] All 6 intelligence modules implemented with documented APIs
- [ ] PostgreSQL and Neo4j schemas deployed and migrated
- [ ] REST API documented with OpenAPI 3.0
- [ ] Frontend implements Dashboard, Scanner, Graph Explorer, Investigations
- [ ] ML models trained, evaluated, and registered in MLflow
- [ ] Docker Compose deployment validated
- [ ] Test coverage ≥ 80% on backend core
- [ ] Security requirements (SSRF, auth, rate limiting) verified
- [ ] Documentation complete: README, API docs, architecture, setup guide

---

*End of SRS Document*