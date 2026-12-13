# Machine Learning Research Strategy
## SENTINEL - AI-Powered Digital Fraud & Threat Intelligence Platform

**Version:** 1.0  
**Date:** 2026-12-13  
**Status:** Draft - Milestone 0

---

## 1. Research Philosophy

### 1.1 Core Principles

1. **Evidence-Based**: Every model choice backed by empirical evaluation on relevant data
2. **Reproducibility**: All experiments tracked in MLflow with pinned dependencies
3. **Interpretability**: Prefer explainable models; use complex models only when justified by performance gains
4. **Robustness**: Evaluate on temporal splits, adversarial examples, and distribution shifts
5. **Calibration**: Probabilities must be well-calibrated for risk aggregation
6. **Transparency**: Document limitations, biases, and failure modes honestly

### 1.2 Evaluation Standards

| Metric | Minimum Threshold | Target |
|--------|------------------|--------|
| Precision (phishing) | 0.85 | 0.92+ |
| Recall (phishing) | 0.80 | 0.90+ |
| F1-Score | 0.82 | 0.91+ |
| PR-AUC | 0.85 | 0.95+ |
| ROC-AUC | 0.90 | 0.98+ |
| Calibration Error (ECE) | < 0.05 | < 0.02 |
| Inference Latency (p95) | < 500ms | < 200ms |

---

## 2. URL Intelligence Engine - Research Plan

### 2.1 Datasets

| Dataset | Source | Size | Labels | License | Use Case |
|---------|--------|------|--------|---------|----------|
| **URL-Phish** | Kaggle/Research | ~500k | benign/phishing | CC BY 4.0 | Primary training |
| **PhishTank** | phishtank.com | ~200k verified | phishing | Community | Validation + TI |
| **OpenPhish** | openphish.com | ~50k/day | phishing | Free for research | Validation + TI |
| **URLhaus** | urlhaus.abuse.ch | ~100k | malware | CC BY 4.0 | Malware class |
| **Benign URLs** | Tranco/UMU | ~1M | benign | Research | Negative class |

### 2.2 Feature Engineering

**Lexical Features (Baseline):**
- URL length, hostname length, path length
- Character entropy (Shannon)
- Digit/letter/special char ratios
- Subdomain count, depth
- Suspicious token presence (login, secure, verify, update, account, etc.)
- IP-based URL detection
- TLD risk scoring (from historical data)
- Punycode/IDN detection
- URL shortening service detection
- Brand name in subdomain/path (fuzzy match)

**Domain Features (Enrichment):**
- Domain age (WHOIS, cached)
- Registrar reputation
- NS/MX record analysis
- SSL certificate features (validity, issuer, SANs)
- Passive DNS history (count, diversity)
- ASN/organization of hosting
- Geo-location of hosting

**Content Features (Controlled Fetch):**
- Page title, meta tags
- Form presence (credential fields)
- Brand logo detection (perceptual hash)
- Favicon analysis
- Redirect chain analysis
- JavaScript entropy

### 2.3 Model Candidates

| Model | Type | Pros | Cons | GPU Required |
|-------|------|------|------|--------------|
| **Logistic Regression** | Linear | Fast, interpretable, calibrated, baseline | Limited non-linear patterns | No |
| **Random Forest** | Ensemble | Robust, feature importance, handles mixed features | Memory heavy, slower inference | No |
| **XGBoost/LightGBM** | Gradient Boosting | SOTA tabular, fast inference, feature importance | Requires tuning | Optional |
| **Char-CNN** | Deep Learning | Learns character patterns, no feature engineering | Needs more data, less interpretable | Yes (small) |
| **URL Transformer** | Deep Learning | Context-aware, transfer learning | Heavy, overkill for lexical | Yes |

### 2.4 Experimental Design

**Phase 1: Baseline (Week 3-4)**
- Logistic Regression on lexical features only
- 5-fold stratified CV, temporal split (older → newer)
- Evaluate on held-out PhishTank/OpenPhish
- Target: PR-AUC > 0.85

**Phase 2: Feature Enrichment (Week 4-5)**
- Add domain features (WHOIS, DNS, SSL)
- Random Forest + XGBoost comparison
- Feature importance analysis
- Ablation studies

**Phase 3: Deep Learning (Week 5-6)**
- Char-CNN on raw URL strings
- Compare with best tabular model
- Only adopt if >2% PR-AUC improvement with acceptable latency

**Phase 4: Ensemble & Calibration (Week 6)**
- Stacked ensemble (LR + RF + XGB)
- Temperature scaling / isotonic regression
- Final model selection for production

### 2.5 Evaluation Protocol

```python
# Temporal split strategy
train_cutoff = "2026-06-01"
val_cutoff = "2026-09-01"

train = df[df.date < train_cutoff]
val = df[(df.date >= train_cutoff) & (df.date < val_cutoff)]
test = df[df.date >= val_cutoff]

# Metrics per class
metrics = {
    'precision_per_class': {},
    'recall_per_class': {},
    'f1_per_class': {},
    'pr_auc': pr_auc_score,
    'roc_auc': roc_auc_score,
    'ece': expected_calibration_error,
    'confusion_matrix': cm,
    'latency_ms': inference_time
}
```

---

## 3. Message Intelligence Engine - Research Plan

### 3.1 Datasets

| Dataset | Source | Size | Labels | License | Use Case |
|---------|--------|------|--------|---------|----------|
| **Nazario Phishing Corpus** | Nazario | ~50k | phishing/ham | Research | Primary |
| **SpamAssassin Public Corpus** | Apache | ~6k | spam/ham | Apache 2.0 | Spam baseline |
| **Enron Email Dataset** | CMU | ~30k | ham | Research | Benign baseline |
| **Phishing Email Datasets** | Kaggle/Research | Various | phishing/legitimate | Various | Augmentation |
| **SMS Spam Collection** | UCI | ~5.5k | spam/ham | Research | SMS baseline |

### 3.2 Feature Engineering

**Traditional NLP Features:**
- TF-IDF (word unigrams/bigrams, char 3-5-grams)
- Linguistic: urgency keywords, authority terms, fear/reward language, readability (Flesch-Kincaid)
- Structural: HTML/text ratio, link count, image count, form count
- Header analysis: SPF/DKIM/DMARC, received hop count, reply-to mismatch
- NER: ORG, PERSON, GPE, MONEY, DATE, PRODUCT counts

**Embedding Features:**
- Sentence-BERT (all-MiniLM-L6-v2) embeddings
- Domain-specific fine-tuned embeddings

### 3.3 Model Candidates

| Model | Type | Pros | Cons | GPU Required |
|-------|------|------|------|--------------|
| **TF-IDF + Logistic Regression** | Linear | Fast, interpretable, strong baseline | No semantic understanding | No |
| **TF-IDF + Linear SVM** | Linear | Often better than LR | No probabilities without calibration | No |
| **FastText** | Shallow NN | Subword info, handles OOV | Less context | Optional |
| **DistilBERT** | Transformer | Strong contextual understanding | Heavier, needs fine-tuning | Yes |
| **DeBERTa-v3-small** | Transformer | Better efficiency/accuracy | Newer, less battle-tested | Yes |

### 3.4 Experimental Design

**Phase 1: Baseline (Week 4-5)**
- TF-IDF (word + char n-grams) + Logistic Regression
- Class weighting for imbalance
- 5-fold CV with stratification
- Target: PR-AUC > 0.88

**Phase 2: Transformer Fine-tuning (Week 5-6)**
- DistilBERT fine-tuned on phishing corpus
- Compare with baseline on same splits
- Few-shot evaluation (100/500/1000 labeled samples)
- Only adopt if >3% PR-AUC improvement

**Phase 3: Explanation Integration (Week 6)**
- LIME for LR/SVM
- Attention visualization for BERT
- Unified explanation format

### 3.5 Special Considerations

- **Header vs Body**: Train separate models, ensemble
- **HTML Sanitization**: Strip scripts, keep structure
- **Multilingual**: Start English-only, document limitation
- **Adversarial Robustness**: Test with homoglyphs, encoding tricks

---

## 4. Transaction Anomaly Intelligence - Research Plan

### 4.1 Datasets

| Dataset | Source | Size | Labels | License | Use Case |
|---------|--------|------|--------|---------|----------|
| **IEEE-CIS Fraud Detection** | Kaggle | ~590k | fraud/legit | Competition | Primary supervised |
| **Bank Account Fraud (BAF)** | Research | ~100k | fraud/legit | Research | Validation |
| **Credit Card Fraud (ULB)** | Kaggle | ~284k | fraud/legit | CC BY 4.0 | Benchmark |
| **Synthetic Financial Data** | Generated | Configurable | Known patterns | Internal | Unit testing |

### 4.2 Feature Engineering

**Temporal Features:**
- Transaction velocity (1h, 24h, 7d, 30d windows)
- Time since last transaction
- Circadian pattern deviation (hour-of-day, day-of-week)
- Burst detection (transactions in short windows)

**Amount Features:**
- Z-score vs account history (rolling 30d)
- Percentile rank in account distribution
- Round number detection
- Currency conversion anomalies

**Merchant/Category Features:**
- Merchant diversity (entropy)
- Category deviation from profile
- New merchant indicator
- MCC code risk scoring

**Geographic/Device Features:**
- Distance from usual location
- New device/IP/country
- Proxy/VPN/Tor detection
- ASN reputation

**Behavioral Profile (Account-level):**
- Rolling statistics (mean, std, skew, kurtosis)
- Transaction graph features (counterparty diversity)
- Peer group comparison (similar accounts)

### 4.3 Model Candidates

| Model | Type | Pros | Cons | Use Case |
|-------|------|------|------|----------|
| **Isolation Forest** | Unsupervised | No labels needed, fast | Assumes anomalies are rare | Baseline unsupervised |
| **Local Outlier Factor** | Unsupervised | Local density | Slow for large datasets | Comparison |
| **XGBoost (Supervised)** | Supervised | High performance, feature importance | Needs labels | Primary supervised |
| **Autoencoder** | Deep Unsupervised | Learns compressed representation | Hard to tune, less interpretable | Research |
| **TabNet** | Deep Supervised | Interpretable attention | Newer, less proven | Experiment |

### 4.4 Experimental Design

**Critical: Separate Evaluation from Phishing Models**
- Never mix transaction anomaly scores with phishing probabilities
- Different base rates, different cost matrices
- Independent threshold calibration

**Phase 1: Unsupervised Baseline (Week 7-8)**
- Isolation Forest on engineered features
- Contamination parameter sweep (0.001-0.05)
- Evaluate on labeled fraud portion only
- Precision@K for analyst review simulation

**Phase 2: Supervised (Week 8-9)**
- XGBoost on IEEE-CIS with temporal splits
- Handle extreme class imbalance (0.1-1% fraud)
- Techniques: SMOTE, class weights, focal loss, undersampling
- Compare with unsupervised as anomaly score feature

**Phase 3: Hybrid & Calibration (Week 9)**
- Combine unsupervised + supervised scores
- Isotonic regression for probability calibration
- Threshold selection by business cost matrix

### 4.5 Evaluation Protocol

```python
# Temporal splits are MANDATORY for transaction data
# Fraud patterns evolve; random split leaks future info

train_end = "2026-06-01"
val_end = "2026-09-01"

# Metrics focused on operational utility
metrics = {
    'precision_at_k': {100: 0.5, 500: 0.3, 1000: 0.2},  # Analyst review capacity
    'recall_at_fpr': {0.001: 0.5, 0.01: 0.8},  # False positive rate targets
    'pr_auc': pr_auc,
    'average_precision': ap,
    'detection_rate_by_amount': {},  # Catch large fraud
    'detection_rate_by_type': {},  # Card-not-present, etc.
}
```

---

## 5. Graph Intelligence Engine - Research Plan

### 5.1 Graph Construction Strategy

**Entity Extraction Pipeline:**
1. Each intelligence module extracts entities → `GraphEntities` dataclass
2. Normalization layer: canonical forms (lowercase domains, defanged URLs)
3. Entity resolution: fuzzy matching, same-as clustering
4. Neo4j upsert with MERGE (idempotent)

**Relationship Discovery:**
- Explicit: CONTAINS (email→URL), RESOLVES_TO (URL→Domain/IP)
- Implicit: CONNECTED_TO (co-hosted, same ASN, redirect chains)
- Threat Intel: INDICATES (indicator→malware/actor)

### 5.2 Graph Algorithms (NetworkX → Neo4j GDS)

| Algorithm | Purpose | Implementation | Frequency |
|-----------|---------|----------------|-----------|
| **Connected Components** | Find isolated clusters | NetworkX/Neo4j | Real-time |
| **Louvain/Leiden** | Community detection | Neo4j GDS | Daily batch |
| **PageRank** | Entity importance | Neo4j GDS | Daily batch |
| **Betweenness Centrality** | Bridge detection | Neo4j GDS | Weekly |
| **Shortest Path** | Investigation trails | Neo4j Cypher | On-demand |
| **Node2Vec/GraphSAGE** | Embeddings for ML | PyG/DGL | Research only |

### 5.3 GNN Research (Conditional)

**Only pursue if:**
- Labeled graph data available (>5k labeled nodes)
- Clear downstream task (node classification, link prediction)
- Baseline (PageRank + features + XGBoost) insufficient
- Computational budget allows (RTX 4060 8GB)

**Potential Tasks:**
- Malicious domain classification (semi-supervised)
- Threat actor attribution (link prediction)
- Campaign clustering (graph clustering)

---

## 6. Risk & Evidence Aggregation - Research Plan

### 6.1 Aggregation Framework

**Not Simple Averaging:**
```python
# WRONG
risk = (url_prob + msg_prob + txn_score) / 3

# RIGHT: Weighted, calibrated, uncertainty-aware
risk_score = sum(
    weight[c] * score[c] * confidence[c] * freshness[c]
    for c in categories
)

uncertainty = 1 - (coverage * reliability * calibration)
```

### 6.2 Evidence Categories & Weights

| Category | Weight | Sources | Calibration Method |
|----------|--------|---------|-------------------|
| Model Predictions | 0.35 | URL, Message, Transaction models | Temperature scaling |
| Threat Intelligence | 0.25 | PhishTank, OpenPhish, URLhaus, STIX | Source reliability scoring |
| Graph Relationships | 0.20 | Shared indicators, clusters, centrality | Graph algorithm confidence |
| Behavioral Anomalies | 0.15 | Velocity, deviation, peer comparison | Statistical significance |
| Analyst Feedback | 0.05 | Historical FP/FN, overrides | Beta posterior |

### 6.3 Research Tasks

1. **Weight Learning**: Use historical analyst decisions to optimize weights (constrained optimization)
2. **Calibration Validation**: Reliability diagrams per category
3. **Uncertainty Quantification**: Conformal prediction for risk scores
4. **Sensitivity Analysis**: How much does each category affect final decision?

---

## 7. MLOps & Monitoring Strategy

### 7.1 Experiment Tracking (MLflow)

```python
# Every training run logs:
mlflow.log_params({
    "model_type": "xgboost",
    "n_estimators": 200,
    "max_depth": 6,
    "learning_rate": 0.1,
    "dataset_version": "urlphish_v2026_06",
    "train_cutoff": "2026-06-01",
    "features": "lexical+domain"
})

mlflow.log_metrics({
    "val_pr_auc": 0.94,
    "val_roc_auc": 0.98,
    "val_ece": 0.018,
    "test_pr_auc": 0.92
})

mlflow.log_artifacts("model/", artifact_path="model")
mlflow.register_model("runs:/<run_id>/model", "url_engine")
```

### 7.2 Model Registry Stages

```
Development → Staging → Production → Archived
     ↑            ↑           ↑
   Any run    Validated   Approved
   promoted   by lead     by team
```

### 7.3 Drift Monitoring (Evidently)

```python
# Weekly drift report
report = Report(metrics=[
    DataDriftPreset(),
    TargetDriftPreset(),
    DataQualityPreset()
])

report.run(
    reference_data=train_features,
    current_data=recent_predictions_features
)
```

**Drift Alerts:**
- Feature PSI > 0.1 → Warning
- Feature PSI > 0.2 → Critical (investigate)
- Target drift detected → Retraining trigger

### 7.4 Performance Monitoring

| Metric | Window | Alert Threshold |
|--------|--------|-----------------|
| Prediction rate | 1 hour | < 50% of baseline |
| Latency p95 | 1 hour | > 2x baseline |
| Class distribution | 1 day | KL-div > 0.1 |
| Confidence distribution | 1 day | Mean shift > 0.05 |
| Drift score | 1 week | Any feature > 0.2 |

---

## 8. Hardware & Resource Planning

### 8.1 Development Hardware (RTX 4060 8GB, 16GB RAM)

| Task | Feasibility | Strategy |
|------|-------------|----------|
| TF-IDF + LR/RF/XGB | ✅ Full | CPU training |
| DistilBERT fine-tune | ⚠️ Tight | Gradient accumulation, batch=4, fp16 |
| Char-CNN | ✅ Full | Small model fits |
| Autoencoder (tabular) | ✅ Full | CPU/GPU |
| GNN (GraphSAGE) | ⚠️ Limited | Subgraph sampling, small hidden dim |
| MLflow tracking | ✅ Full | Local SQLite backend |

### 8.2 Cloud Fallback (If Needed)

- **Training**: Google Colab Pro / Kaggle Kernels / Vast.ai spot instances
- **Inference**: Quantized ONNX models on CPU
- **MLflow**: Hosted DagsHub or self-hosted on cheap VM

---

## 9. Dataset Acquisition & Preparation Checklist

### 9.1 URL Datasets
- [ ] Download URL-Phish from Kaggle
- [ ] Set up PhishTank API access (register for key)
- [ ] Set up OpenPhish feed parsing
- [ ] Download URLhaus CSV exports
- [ ] Get Tranco top 1M for benign samples
- [ ] Verify licenses, document in `docs/research/datasets/`

### 9.2 Message Datasets
- [ ] Download Nazario corpus
- [ ] Download SpamAssassin corpus
- [ ] Download Enron dataset
- [ ] Find SMS spam dataset
- [ ] Create unified preprocessing pipeline

### 9.3 Transaction Datasets
- [ ] Download IEEE-CIS from Kaggle
- [ ] Download BAF dataset
- [ ] Download ULB credit card dataset
- [ ] Build synthetic transaction generator for unit tests

### 9.4 Threat Intelligence Feeds
- [ ] PhishTank API integration
- [ ] OpenPhish feed parser
- [ ] URLhaus feed parser
- [ ] STIX/TAXII client setup

---

## 10. Reproducibility Checklist

- [ ] All experiments in MLflow with `mlflow.projects` or `mlflow.run`
- [ ] Dependency pinning: `requirements.txt` + `requirements-lock.txt` (pip-tools)
- [ ] Random seeds fixed (numpy, torch, sklearn, python hash)
- [ ] Data versioning: DVC or MLflow artifacts for datasets
- [ ] Code versioning: Git commit SHA logged with every run
- [ ] Environment: Conda env export or Docker image for training

---

## 11. Ethical & Responsible AI

### 11.1 Bias Considerations
- Geographic bias in threat intel (Western-centric feeds)
- Language bias (English-dominant training data)
- Legitimate services flagged (URL shorteners, new domains)

### 11.2 Mitigation
- Document known biases in model cards
- Regular evaluation on diverse test sets
- Human-in-the-loop for high-stakes decisions
- False positive feedback loop

### 11.3 Privacy
- No PII in training data (hash account IDs)
- Differential privacy for aggregated stats
- Data retention policies

---

*End of ML Research Strategy Document*