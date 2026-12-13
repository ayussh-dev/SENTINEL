# Risk Assessment
## SENTINEL - AI-Powered Digital Fraud & Threat Intelligence Platform

**Version:** 1.0  
**Date:** 2026-12-13  
**Status:** Draft - Milestone 0

---

## 1. Technical Risks

### 1.1 Machine Learning Risks

| Risk | Likelihood | Impact | Mitigation |
|------|------------|--------|------------|
| **Insufficient model performance** - Models don't meet accuracy thresholds on real-world data | Medium | High | - Start with strong baselines (LR, RF, XGB)<br>- Use proven public datasets<br>- Set realistic thresholds (PR-AUC > 0.85)<br>- Human-in-the-loop for decisions |
| **Data leakage in evaluation** - Temporal leakage inflates metrics | Medium | Critical | - Strict temporal splits (train < val < test)<br>- No feature engineering on future data<br>- Automated leakage checks in CI |
| **Class imbalance handling fails** - Fraud/phishing rates <1% break models | High | High | - Multiple techniques: class weights, focal loss, undersampling<br>- Evaluate on Precision@K, not accuracy<br>- Separate anomaly vs supervised evaluation |
| **Model drift in production** - Threat patterns evolve, models degrade | High | Medium | - Daily drift monitoring (Evidently)<br>- Retraining triggers on PSI > 0.2<br>- Model versioning for instant rollback |
| **Overfitting to specific datasets** - Models memorize PhishTank patterns | Medium | Medium | - Cross-dataset validation<br>- Hold out entire sources (e.g., no URLhaus in train)<br>- Adversarial test sets |
| **GPU memory constraints** - RTX 4060 8GB limits model size | High | Medium | - Use quantization (int8/float16)<br>- DistilBERT not BERT-large<br>- Gradient accumulation<br>- CPU fallback for inference |

### 1.2 Graph Database Risks

| Risk | Likelihood | Impact | Mitigation |
|------|------------|--------|------------|
| **Neo4j performance at scale** - Query latency grows with graph size | Medium | High | - Proper indexes on all query patterns<br>- Native projections for GDS<br>- Pagination + depth limits on expansion<br>- Monitor query plans with PROFILE |
| **Entity resolution failures** - Duplicate entities fragment graph | Medium | High | - Strong normalization (canonical forms)<br>- Fuzzy matching with configurable thresholds<br>- Manual merge API for analysts<br>- Periodic deduplication job |
| **Graph schema evolution** - New node/rel types break queries | Low | Medium | - Version-agnostic Cypher (optional match)<br>- Migration scripts for schema changes<br>- Integration tests for graph queries |

### 1.3 Backend & Infrastructure Risks

| Risk | Likelihood | Impact | Mitigation |
|------|------------|--------|------------|
| **SSRF vulnerabilities in URL analysis** - Malicious URLs hit internal services | High | Critical | - Block all private/link-local/reserved IPs<br>- Allowlist only http/https schemes<br>- Timeout + redirect limits<br>- Isolated fetch environment (future) |
| **Celery task queue overload** - Analysis bursts block workers | Medium | Medium | - Priority queues (analysis > graph > maintenance)<br>- Autoscaling workers (K8s) or max concurrency<br>- Circuit breaker for external APIs |
| **Database connection exhaustion** - Pool starvation under load | Medium | High | - Connection pooling (SQLAlchemy + pgbouncer)<br>- Async DB driver (asyncpg)<br>- Query timeouts |
| **Redis memory pressure** - Cache + Celery broker + WebSocket | Medium | Medium | - Separate Redis instances (or DBs) for cache vs queue<br>- TTL on all keys<br>- Monitor memory, alert at 80% |

---

## 2. Security Risks

### 2.1 Application Security

| Risk | Likelihood | Impact | Mitigation |
|------|------------|--------|------------|
| **Authentication bypass** - JWT flaws, token replay | Low | Critical | - Short access tokens (15 min)<br>- Refresh token rotation + reuse detection<br>- Argon2id with high memory cost<br>- Rate limit auth endpoints aggressively |
| **Authorization flaws** - RBAC bypass, IDOR | Low | High | - Centralized permission checks<br>- Resource-level policies (RLS in PostgreSQL)<br>- Automated authz tests in CI |
| **Injection attacks** - SQL, Cypher, command injection | Low | Critical | - Parameterized queries only (SQLAlchemy, Neo4j params)<br>- No dynamic query construction<br>- Input validation at API boundary |
| **File upload vulnerabilities** - Malicious file execution | Medium | High | - Type validation (magic bytes, not extension)<br>- Size limits<br>- Quarantine scanned by ClamAV<br>- No direct execution |
| **Cross-site scripting (XSS)** - User content in reports/notes | Medium | Medium | - Content Security Policy<br>- Sanitize markdown (DOMPurify)<br>- HttpOnly cookies for tokens |

### 2.2 Data Security

| Risk | Likelihood | Impact | Mitigation |
|------|------------|--------|------------|
| **PII exposure** - Email content, account details in logs | Medium | High | - Structured logging (no raw content)<br>- Field-level encryption for sensitive data<br>- Data retention policies |
| **Threat intel poisoning** - Malicious feeds corrupt database | Low | Medium | - Source reputation scoring<br>- Manual review for new feed sources<br>- Confidence thresholds for auto-ingest |
| **Model extraction attacks** - Adversaries probe API to clone models | Low | Medium | - Rate limiting on analysis endpoints<br>- Prediction noise (optional)<br>- Monitor for systematic probing |

---

## 3. Operational Risks

### 3.1 Development Risks

| Risk | Likelihood | Impact | Mitigation |
|------|------------|--------|------------|
| **Scope creep** - Adding features beyond MVP | High | Medium | - Strict MVP definition (this doc)<br>- Phase-gated approvals<br>- "Nice to have" tracked separately |
| **Technical debt accumulation** - Rushed code without tests | Medium | High | - Definition of Done includes tests<br>- CI enforces coverage ≥80%<br>- Regular refactoring sprints |
| **Single developer bottleneck** - Bus factor = 1 | High | Critical | - Comprehensive documentation<br>- Clean architecture, modular code<br>- Public repo for community bus factor |
| **Timeline slippage** - Weeks 1-5 take longer than planned | High | Medium | - 2-week buffer in 20-week plan<br>- Cuttable Phase 4 items identified<br>- Weekly progress reviews |

### 3.2 Deployment & Hosting Risks

| Risk | Likelihood | Impact | Mitigation |
|------|------------|--------|------------|
| **Cloud costs exceed budget** - Managed DBs, GPU instances | Medium | High | - Start with free tiers (Neon, Neo4j Aura, Render)<br>- Cost monitoring alerts<br>- Local Docker fallback for demo |
| **Domain/SSL certificate issues** - HTTPS required for cookies | Low | Medium | - Let's Encrypt via Caddy/Traefik<br>- Automated renewal<br>- Test in staging first |
| **Backup/restore failure** - Data loss scenario | Low | Critical | - Automated daily backups (PostgreSQL, Neo4j)<br>- Monthly restore test<br>- Point-in-time recovery configured |

---

## 4. Hardware & Budget Constraints

### 4.1 Development Hardware (ASUS TUF, RTX 4060 8GB, 16GB RAM)

| Constraint | Impact | Workaround |
|------------|--------|------------|
| **8GB VRAM** | Limits batch size, model size | - Gradient accumulation<br>- fp16/bf16 training<br>- Quantized inference (ONNX int8)<br>- CPU training for tree models |
| **16GB System RAM** | Limits concurrent services | - Docker memory limits<br>- Run MLflow, Neo4j, PostgreSQL selectively<br>- Use SQLite for MLflow in dev |
| **No dedicated GPU for inference** | Production inference on CPU | - Export models to ONNX<br>- Quantize to int8<br>- Batch inference requests<br>- Consider CPU-optimized XGBoost/LightGBM |

### 4.2 Budget Constraints (Student/Individual)

| Expense | Estimated Cost | Strategy |
|---------|---------------|----------|
| **Domain name** | $10-15/yr | Buy single domain |
| **Cloud hosting (demo)** | $0-20/mo | Free tiers: Render, Vercel, Neon, Neo4j Aura |
| **MLflow hosting** | $0 | Self-hosted on same VM or DagsHub free |
| **Monitoring** | $0 | Grafana Cloud free tier / UptimeRobot free |
| **CI/CD** | $0 | GitHub Actions free for public repos |
| **SSL/TLS** | $0 | Let's Encrypt |
| **Total Monthly** | **$0-20** | All free tiers where possible |

---

## 5. Legal & Compliance Risks

| Risk | Likelihood | Impact | Mitigation |
|------|------------|--------|------------|
| **Dataset license violations** - Using non-commercial data commercially | Medium | High | - Verify every dataset license<br>- Document in `docs/research/datasets/LICENSES.md`<br>- Use only CC BY, MIT, Apache, or research-use |
| **GDPR/Privacy** - Processing email content, IPs | Low | High | - No persistent PII storage without consent<br>- Pseudonymize account IDs<br>- Data deletion API |
| **Computer Fraud and Abuse Act** - URL fetching could be unauthorized access | Low | Medium | - Only fetch public HTTP/HTTPS<br>- Respect robots.txt (optional)<br>- No authentication bypass |
| **Export controls** - Cryptography (Argon2id, TLS) | Very Low | Low | - Use standard libraries (passlib, cryptography)<br>- No custom crypto |

---

## 6. Risk Register Summary

### Top 10 Risks (Priority Order)

| # | Risk | Category | Score (L×I) | Owner | Status |
|---|------|----------|-------------|-------|--------|
| 1 | SSRF in URL analysis | Security | High × Critical | Backend Lead | **Mitigated in design** |
| 2 | Model performance below threshold | Technical | Medium × High | ML Engineer | **Continuous evaluation** |
| 3 | Single developer bottleneck | Operational | High × Critical | PM | **Documentation + modular code** |
| 4 | GPU memory limits model choices | Technical | High × Medium | ML Engineer | **Quantization, CPU fallback** |
| 5 | Neo4j query performance at scale | Technical | Medium × High | Backend Lead | **Indexes, projections, limits** |
| 6 | Timeline slippage on backend | Operational | High × Medium | PM | **Buffer weeks, cuttable scope** |
| 7 | Dataset license compliance | Legal | Medium × High | ML Engineer | **License audit before use** |
| 8 | Cloud cost overrun | Financial | Medium × High | PM | **Free tiers, monitoring** |
| 9 | Auth/Authorization flaws | Security | Low × Critical | Backend Lead | **Centralized checks, tests** |
| 10 | Data drift degrades models | Technical | High × Medium | ML Engineer | **Daily monitoring, retrain triggers** |

---

## 7. Risk Monitoring Plan

| Frequency | Activity | Artifact |
|-----------|----------|----------|
| **Daily** | CI pipeline runs (tests, lint, security scan) | GitHub Actions results |
| **Weekly** | Progress review vs roadmap | Updated roadmap, blockers list |
| **Weekly** | Model metrics check (MLflow) | Drift alerts, performance trends |
| **Bi-weekly** | Security dependency scan (Dependabot) | PRs for updates |
| **Monthly** | Backup restore test | Restore verification log |
| **Per Release** | Full security audit (bandit, semgrep) | Audit report |
| **Per Milestone** | Architecture decision review | Updated ADRs |

---

## 8. Go/No-Go Criteria for Milestones

### M1 (Week 5) - Foundation
- [ ] All auth flows work (register, login, refresh, logout)
- [ ] Analysis submission returns submission_id
- [ ] WebSocket delivers progress updates
- [ ] URL engine returns lexical features + LR prediction
- [ ] Message engine returns TF-IDF/LR prediction
- [ ] Test coverage ≥ 80%
- [ ] No critical bandit findings

### M2 (Week 10) - Intelligence MVP
- [ ] All 3 engines functional with trained models
- [ ] Graph populated from all modules
- [ ] Risk engine produces explainable scores
- [ ] Case CRUD + report generation works
- [ ] End-to-end flow verified manually

### M3 (Week 15) - Full Stack
- [ ] Frontend: Dashboard, Scanner, Graph, Investigations
- [ ] All user workflows work in browser
- [ ] Real-time updates via WebSocket
- [ ] Reports download correctly

### M4 (Week 20) - Production Release
- [ ] Public demo URL accessible
- [ ] All monitoring dashboards green
- [ ] Load test passes (100 concurrent, p95<500ms)
- [ ] Security audit clean
- [ ] Documentation complete
- [ ] v1.0.0 tagged on GitHub

---

*End of Risk Assessment*