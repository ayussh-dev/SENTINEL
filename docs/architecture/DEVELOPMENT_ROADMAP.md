# 20-Week Development Roadmap
## SENTINEL - AI-Powered Digital Fraud & Threat Intelligence Platform

**Version:** 1.0  
**Date:** 2026-12-13  
**Status:** Draft - Milestone 0

---

## 1. Roadmap Overview

This roadmap divides the 20-week development into **4 Phases** with clear milestones, deliverables, and acceptance criteria. Each phase builds on the previous one.

| Phase | Weeks | Focus | Key Deliverable |
|-------|-------|-------|-----------------|
| **Phase 0** | 0 | Specification & Architecture | This document + all architecture docs |
| **Phase 1** | 1-5 | Foundation & Core Backend | Running API, Auth, Database, Basic Analysis |
| **Phase 2** | 6-10 | Intelligence Modules MVP | URL, Message, Transaction engines working |
| **Phase 3** | 11-15 | Graph, Risk, Investigation | End-to-end investigation workflow |
| **Phase 4** | 16-20 | Frontend, MLOps, Polish | Demo-ready platform |

---

## 2. Phase 0: Specification & Architecture (Week 0) ✅ COMPLETED

### Deliverables Completed
- [x] Software Requirements Specification (SRS)
- [x] System Architecture Document
- [x] PostgreSQL Schema
- [x] Neo4j Graph Schema
- [x] API Contracts
- [x] ML Research Strategy
- [x] Development Roadmap (this document)
- [x] Risk Assessment
- [x] Repository Structure Initialization

### Acceptance Criteria
- [x] All documents reviewed and approved
- [x] Directory structure created
- [x] Technical decisions documented (ADRs)

---

## 3. Phase 1: Foundation & Core Backend (Weeks 1-5)

### Week 1: Project Setup & Infrastructure

| Task | Description | Acceptance Criteria |
|------|-------------|---------------------|
| 1.1 | Initialize Git repo with `.gitignore`, `README.md`, `LICENSE` | Repo pushes to GitHub |
| 1.2 | Create `docker-compose.yml` with PostgreSQL, Neo4j, Redis, MLflow | `docker-compose up -d` starts all services |
| 1.3 | Create `.env.example` with all required variables | Documented config template |
| 1.4 | Set up FastAPI project structure with Poetry/pip-tools | `poetry install` works |
| 1.5 | Configure Ruff, Black, MyPy, pre-commit hooks | CI passes linting |
| 1.6 | Set up GitHub Actions CI pipeline | Lint + typecheck on PR |

**Week 1 Deliverable:** Running infrastructure stack + CI pipeline

### Week 2: Database & Auth Foundation

| Task | Description | Acceptance Criteria |
|------|-------------|---------------------|
| 2.1 | Implement PostgreSQL migrations (Alembic) from schema | `alembic upgrade head` creates all tables |
| 2.2 | Implement Neo4j constraints & indexes from schema | Constraints verified in Neo4j Browser |
| 2.3 | Implement User model, password hashing (Argon2id) | Unit tests pass |
| 2.4 | Implement JWT auth (access + refresh tokens) | Login/refresh/logout endpoints work |
| 2.5 | Implement RBAC middleware (admin/analyst/viewer) | Role-based endpoint protection |
| 2.6 | Implement rate limiting middleware | Rate limits enforced |
| 2.7 | Write unit tests for auth (≥80% coverage) | `pytest --cov=app.auth` ≥80% |

**Week 2 Deliverable:** Working authentication system with tests

### Week 3: Evidence Ingestion & Analysis Framework

| Task | Description | Acceptance Criteria |
|------|-------------|---------------------|
| 3.1 | Create Evidence model and CRUD API | POST/GET `/evidence` works |
| 3.2 | Create AnalysisResult model and storage | Results persist with evidence link |
| 3.3 | Build `IntelligenceModule` base class and interface | Abstract base class defined |
| 3.4 | Implement Celery + Redis for async tasks | Task queue processes jobs |
| 3.5 | Create analysis submission endpoints | POST `/analyze/url|message|transaction` returns submission_id |
| 3.6 | Implement WebSocket for analysis progress | Real-time updates in browser |
| 3.7 | Add request validation (Pydantic) for all endpoints | Invalid requests return 422 |

**Week 3 Deliverable:** Analysis submission pipeline working end-to-end

### Week 4: URL Intelligence Engine - Core

| Task | Description | Acceptance Criteria |
|------|-------------|---------------------|
| 4.1 | Implement URL parser & normalizer (RFC 3986) | Handles edge cases, tests pass |
| 4.2 | Implement lexical feature extractor | 20+ features extracted |
| 4.3 | Implement domain analyzer (Public Suffix List) | Extracts registrable domain, TLD |
| 4.4 | Implement threat intel lookup (PhishTank cache) | Cached lookups < 10ms |
| 4.5 | Build Logistic Regression baseline model | Trained on URL-Phish, PR-AUC > 0.85 |
| 4.6 | Integrate model into URL engine module | `/analyze/url` returns prediction |
| 4.7 | Add explanation generator (feature weights) | Indicators returned with prediction |
| 4.8 | Write unit + integration tests | ≥80% coverage |

**Week 4 Deliverable:** URL analysis working with baseline ML model

### Week 5: Message Intelligence Engine - Core

| Task | Description | Acceptance Criteria |
|------|-------------|---------------------|
| 5.1 | Implement email parser (headers, body, MIME) | Parses RFC 5322 emails |
| 5.2 | Implement linguistic feature extractor | Urgency, authority, fear/reward keywords |
| 5.3 | Implement URL extraction from messages | Finds all URLs, submits to URL engine |
| 5.4 | Implement NER (spaCy) for entities | ORG, PERSON, GPE, MONEY, DATE |
| 5.5 | Build TF-IDF + Logistic Regression baseline | Trained on Nazario corpus, PR-AUC > 0.88 |
| 5.6 | Integrate model into Message engine | `/analyze/message` returns prediction |
| 5.7 | Add explanation generator (LIME) | Text spans highlighted |
| 5.8 | Write unit + integration tests | ≥80% coverage |

**Week 5 Deliverable:** Message analysis working with baseline ML model

---

### Phase 1 Acceptance Criteria (End of Week 5)
- [ ] `docker-compose up` brings up full stack
- [ ] User can register, login, get JWT
- [ ] User can submit URL/email for analysis
- [ ] Analysis runs asynchronously, returns results via WebSocket
- [ ] URL engine: lexical features + LR model + PhishTank lookup
- [ ] Message engine: email parsing + TF-IDF/LR + NER
- [ ] All core endpoints have OpenAPI docs at `/docs`
- [ ] Backend test coverage ≥ 80%
- [ ] No critical security vulnerabilities (bandit scan clean)

---

## 4. Phase 2: Intelligence Modules MVP (Weeks 6-10)

### Week 6: Transaction Intelligence Engine

| Task | Description | Acceptance Criteria |
|------|-------------|---------------------|
| 6.1 | Implement transaction parser & validator | Handles IEEE-CIS schema |
| 6.2 | Build temporal feature engineering | Velocity, circadian, burst features |
| 6.3 | Build behavioral feature engineering | Z-scores, merchant diversity, geo |
| 6.4 | Implement Isolation Forest baseline | Unsupervised anomaly detection |
| 6.5 | Implement XGBoost supervised model | Trained on IEEE-CIS temporal split |
| 6.6 | Calibrate models (isotonic regression) | Reliability diagrams look good |
| 6.7 | Integrate into Transaction engine | `/analyze/transaction` works |
| 6.8 | **Critical**: Separate evaluation from phishing | Independent test set, own metrics |

**Week 6 Deliverable:** Transaction anomaly detection working

### Week 7: Graph Intelligence Engine - Foundation

| Task | Description | Acceptance Criteria |
|------|-------------|---------------------|
| 7.1 | Define Neo4j node/relationship models (Python) | OGM or raw Cypher helpers |
| 7.2 | Implement entity normalization (canonical forms) | Consistent IDs across modules |
| 7.3 | Implement entity resolution (fuzzy matching) | Merges same entities |
| 7.4 | Build Neo4j writer (batched MERGE) | Handles 1000+ entities/sec |
| 7.5 | Connect URL engine → Graph (URL, Domain, IP) | Entities appear in Neo4j |
| 7.6 | Connect Message engine → Graph (Email, URLs, NER) | Entities appear in Neo4j |
| 7.7 | Connect Transaction engine → Graph (Txn, Accounts) | Entities appear in Neo4j |
| 7.8 | Implement connected component detection | API returns components |

**Week 7 Deliverable:** Entities from all 3 modules persisted in Neo4j

### Week 8: Graph Intelligence Engine - Analytics

| Task | Description | Acceptance Criteria |
|------|-------------|---------------------|
| 8.1 | Implement NetworkX batch analytics job | Daily Celery task |
| 8.2 | Louvain community detection | Communities stored on nodes |
| 8.3 | PageRank centrality computation | Scores stored on nodes |
| 8.4 | Betweenness centrality (bridge detection) | Bridge nodes identified |
| 8.5 | Shared-indicator cluster detection | Cross-case clusters found |
| 8.6 | Build Graph Query API (neighbors, paths) | `/graph/nodes/{id}/neighbors` works |
| 8.7 | Build Graph Search API | `/graph/search` with fuzzy matching |
| 8.8 | Graph Explorer backend endpoints | All endpoints documented |

**Week 8 Deliverable:** Graph analytics running, query APIs functional

### Week 9: Risk & Evidence Intelligence Engine

| Task | Description | Acceptance Criteria |
|------|-------------|---------------------|
| 9.1 | Define evidence categories & weights | Configurable via system_config |
| 9.2 | Implement evidence collector (all modules) | Aggregates AnalysisResults + Graph |
| 9.3 | Implement confidence calibration per category | Temperature scaling applied |
| 9.4 | Implement freshness & reliability scoring | Time decay, source reputation |
| 9.5 | Build weighted risk aggregation | Formula from architecture doc |
| 9.6 | Implement uncertainty quantification | Coverage × reliability × calibration |
| 9.7 | Risk assessment API endpoint | Returns score, level, factors, uncertainty |
| 9.8 | Explainable risk breakdown | Factor contributions visible |

**Week 9 Deliverable:** Risk engine produces explainable assessments

### Week 10: Investigation Engine - Core

| Task | Description | Acceptance Criteria |
|------|-------------|---------------------|
| 10.1 | Implement Case CRUD API | Create, read, update, list cases |
| 10.2 | Implement evidence linking to cases | POST `/cases/{id}/evidence` |
| 10.3 | Implement investigation timeline | Auto-events + manual notes |
| 10.4 | Implement analyst notes (markdown) | Rich text with mentions |
| 10.5 | Link graph entities to cases | `case_graph_entities` table |
| 10.6 | Implement case-graph integration | GET `/cases/{id}/graph` returns subgraph |
| 10.7 | Build PDF report generator (WeasyPrint) | Professional report output |
| 10.8 | Build JSON report generator | Machine-readable export |

**Week 10 Deliverable:** Full investigation lifecycle working

---

### Phase 2 Acceptance Criteria (End of Week 10)
- [ ] All 3 analysis engines functional with ML models
- [ ] Graph populated with entities from all modules
- [ ] Graph analytics (communities, centrality) computed
- [ ] Risk engine aggregates evidence with explanations
- [ ] Investigation cases can be created, viewed, reported
- [ ] End-to-end: Submit URL → Analysis → Create Case → View Graph → Generate Report
- [ ] All APIs documented in OpenAPI

---

## 5. Phase 3: Graph, Risk, Investigation Polish (Weeks 11-15)

### Week 11: Threat Intelligence Integration

| Task | Description | Acceptance Criteria |
|------|-------------|---------------------|
| 11.1 | Implement PhishTank feed polling (15 min) | Indicators ingested, stored |
| 11.2 | Implement OpenPhish feed polling (30 min) | Indicators ingested |
| 11.3 | Implement URLhaus feed polling (1 hour) | Malware URLs ingested |
| 11.4 | Build STIX 2.1 ingestion pipeline | POST `/threat-intel/ingest/stix` |
| 11.5 | Build TAXII 2.1 client (optional) | Connects to TAXII server |
| 11.6 | Threat indicator matching in analysis | TI matches appear in indicators |
| 11.7 | Indicator TTL expiration job | Expired indicators deactivated |
| 11.8 | Threat intel search API | Filter by type, source, tags |

**Week 11 Deliverable:** Automated threat intel ingestion + matching

### Week 12: Model Management & MLOps

| Task | Description | Acceptance Criteria |
|------|-------------|---------------------|
| 12.1 | Set up MLflow tracking server (Docker) | UI accessible at :5000 |
| 12.2 | Integrate MLflow in training scripts | Experiments logged automatically |
| 12.3 | Implement model registry (versioning) | Semantic versions in PostgreSQL |
| 12.4 | Model promotion API (dev→staging→prod) | POST `/models/{module}/versions/{v}/promote` |
| 12.5 | Prediction logging for monitoring | All predictions logged to PostgreSQL |
| 12.6 | Evidently drift detection job (daily) | Drift reports in database |
| 12.7 | Model metrics API | `/models/metrics` returns current stats |
| 12.8 | Model rollback capability | One-click rollback to previous version |

**Week 12 Deliverable:** Full MLOps pipeline operational

### Week 13: Frontend - Foundation & Dashboard

| Task | Description | Acceptance Criteria |
|------|-------------|---------------------|
| 13.1 | Initialize React + TypeScript + Vite project | `npm run dev` works |
| 13.2 | Configure Tailwind CSS + design system | Dark theme, components |
| 13.3 | Set up React Router + auth context | Protected routes |
| 13.4 | Build login/register pages | JWT stored securely |
| 13.5 | Build main layout (sidebar, header) | Responsive navigation |
| 13.6 | Build Security Dashboard | Real metrics from API |
| 13.7 | Add WebSocket connection for live updates | Dashboard updates in real-time |
| 13.8 | Configure ESLint, Prettier, TypeScript strict | CI passes |

**Week 13 Deliverable:** Frontend scaffold + Dashboard with live data

### Week 14: Frontend - Threat Scanner & Analysis Views

| Task | Description | Acceptance Criteria |
|------|-------------|---------------------|
| 14.1 | Build Threat Scanner page | Unified submission form |
| 14.2 | Real-time analysis progress (WebSocket) | Progress bar, stage updates |
| 14.3 | URL analysis results view | Indicators, evidence, entities |
| 14.4 | Message analysis results view | Highlighted text, NER, URLs |
| 14.5 | Transaction analysis results view | Anomaly scores, feature contributions |
| 14.6 | "Create Case" button from results | Prefills case with evidence |
| 14.7 | Error handling & loading states | User-friendly feedback |

**Week 14 Deliverable:** Full analysis submission & results UI

### Week 15: Frontend - Graph Explorer & Investigation Workspace

| Task | Description | Acceptance Criteria |
|------|-------------|---------------------|
| 15.1 | Integrate React Flow for graph viz | Nodes, edges, pan/zoom |
| 15.2 | Graph Explorer page | Search, expand, filter |
| 15.3 | Node detail panel | Properties, cases, threat intel |
| 15.4 | Case list page | Filterable, sortable table |
| 15.5 | Investigation Workspace | Tabs: Evidence, Timeline, Graph, Notes, Risk |
| 15.6 | Case graph tab (embedded explorer) | Scoped to case entities |
| 15.7 | Report generation UI | PDF/JSON download |
| 15.8 | Analyst notes editor (markdown) | Rich text with toolbar |

**Week 15 Deliverable:** Complete investigation workflow in UI

---

### Phase 3 Acceptance Criteria (End of Week 15)
- [ ] Threat intel feeds ingesting automatically
- [ ] MLflow tracking experiments, model registry working
- [ ] Drift detection running daily
- [ ] Frontend: Dashboard, Scanner, Graph Explorer, Investigations
- [ ] Full end-to-end workflow in browser
- [ ] Reports generate and download correctly
- [ ] All user interactions have proper loading/error states

---

## 6. Phase 4: Polish, Monitoring, Demo Prep (Weeks 16-20)

### Week 16: Model Monitoring Frontend & Admin

| Task | Description | Acceptance Criteria |
|------|-------------|---------------------|
| 16.1 | Build Model Monitoring page | Version table, metrics charts |
| 16.2 | Prediction distribution charts | Recharts histograms |
| 16.3 | Drift indicators visualization | Alert badges, trend lines |
| 16.4 | Latency percentile charts | p50/p95/p99 over time |
| 16.5 | Admin panel (users, audit logs) | Role management, log viewer |
| 16.6 | System health page | `/system/health` visualization |

**Week 16 Deliverable:** Monitoring UI + Admin panel

### Week 17: Security Hardening & Testing

| Task | Description | Acceptance Criteria |
|------|-------------|---------------------|
| 17.1 | SSRF protection audit for URL analysis | All vectors blocked |
| 17.2 | Input validation audit (all endpoints) | Fuzzing tests pass |
| 17.3 | Rate limiting stress test | Limits hold under load |
| 17.4 | Auth security audit (token rotation, expiry) | No token reuse vulnerabilities |
| 17.5 | Dependency vulnerability scan (Snyk/Dependabot) | 0 critical/high |
| 17.6 | Database RLS policy verification | Users only see own data |
| 17.7 | Audit log completeness check | All mutations logged |
| 17.8 | Penetration testing (basic) | No critical findings |

**Week 17 Deliverable:** Security audit report + fixes applied

### Week 18: Performance Optimization & Load Testing

| Task | Description | Acceptance Criteria |
|------|-------------|---------------------|
| 18.1 | API latency profiling (py-spy) | Bottlenecks identified |
| 18.2 | Database query optimization (EXPLAIN ANALYZE) | Slow queries fixed |
| 18.3 | Neo4j query optimization (PROFILE) | Graph queries < 300ms p95 |
| 18.4 | Caching strategy (Redis) | Hot endpoints cached |
| 18.5 | Load test (Locust) - 100 concurrent users | p95 < 500ms, 0% errors |
| 18.6 | ML inference optimization (ONNX/quantization) | Models run fast on CPU |
| 18.7 | Frontend bundle analysis | < 500KB initial JS |
| 18.8 | WebSocket connection scaling | 500+ concurrent connections |

**Week 18 Deliverable:** Load test report + optimizations applied

### Week 19: Documentation & Demo Preparation

| Task | Description | Acceptance Criteria |
|------|-------------|---------------------|
| 19.1 | Write comprehensive README | Setup, architecture, usage |
| 19.2 | Create API documentation (Redoc) | Published at `/redoc` |
| 19.3 | Write architecture decision records (ADRs) | In `docs/architecture/adrs/` |
| 19.4 | Document dataset sources & licenses | `docs/research/datasets/` |
| 19.5 | Document ML experimental results | Tables, charts in `docs/experiments/` |
| 19.6 | Create user guide / analyst workflow | Screenshots + steps |
| 19.7 | Record demo video (5-10 min) | Shows full workflow |
| 19.8 | Prepare deployment guide | Docker, cloud, env vars |

**Week 19 Deliverable:** Complete documentation package

### Week 20: Deployment & Final Polish

| Task | Description | Acceptance Criteria |
|------|-------------|---------------------|
| 20.1 | Production Dockerfiles (multi-stage) | < 500MB images |
| 20.2 | Production docker-compose.yml | Separate from dev |
| 20.3 | Deploy to cloud (Render/Vercel/VM) | Public demo URL works |
| 20.4 | Configure managed PostgreSQL (Neon/Supabase) | Production DB connected |
| 20.5 | Configure Neo4j Aura or self-hosted | Production graph connected |
| 20.6 | Set up monitoring (Grafana Cloud/UptimeRobot) | Alerts configured |
| 20.7 | Final end-to-end testing | All flows work in production |
| 20.8 | GitHub release v1.0.0 | Tagged, changelog generated |

**Week 20 Deliverable:** **Production deployment live + v1.0.0 release**

---

## 7. Milestone Summary

| Milestone | Week | Name | Key Outcome |
|-----------|------|------|-------------|
| M0 | 0 | Specification Complete | All architecture docs done |
| M1 | 5 | Foundation Complete | Auth, API, async pipeline, basic URL/Message analysis |
| M2 | 10 | Intelligence MVP | All 3 engines + Graph + Risk + Investigation core |
| M3 | 15 | Full Stack Working | Frontend complete, end-to-end workflow in browser |
| M4 | 20 | **Production Release** | Live demo, docs, monitoring, v1.0.0 |

---

## 8. Resource Allocation (Solo Developer)

| Area | Weeks | Hours/Week | Notes |
|------|-------|------------|-------|
| Backend/API | 1-15 | 15-20 | Core implementation |
| ML/Experiments | 4-12 | 10-15 | Training, evaluation, iteration |
| Frontend | 13-15 | 15-20 | Intensive UI development |
| MLOps/Infra | 12, 16-18 | 5-10 | Monitoring, optimization |
| Security/Testing | 17-18 | 10-15 | Hardening, load testing |
| Documentation | 19 | 15-20 | Comprehensive docs |
| Deployment | 20 | 10-15 | Cloud setup, launch |

**Total Estimated Effort:** ~500-600 hours over 20 weeks

---

## 9. Buffer & Contingency

- **2 weeks buffer** built into 20-week timeline (Phases have slack)
- If behind: Cut Phase 4 polish (monitoring UI, admin panel) - core functionality remains
- If ahead: Add TAXII integration, GNN experiment, collaborative features

---

*End of Development Roadmap*