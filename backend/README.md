# SENTINEL
## AI-Powered Digital Fraud & Threat Intelligence Platform

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Python 3.11+](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/downloads/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.109+-green.svg)](https://fastapi.tiangolo.com/)
[![React 18](https://img.shields.io/badge/React-18+-blue.svg)](https://react.dev/)
[![TypeScript](https://img.shields.io/badge/TypeScript-5+-blue.svg)](https://www.typescriptlang.org/)

> **SENTINEL** is a production-grade cybersecurity intelligence platform that combines machine learning, graph intelligence, and threat intelligence to analyze suspicious digital activity, detect fraud and threats, connect related evidence, and generate explainable investigation reports.

---

## 🎯 Project Overview

SENTINEL addresses the need for intelligent, evidence-based threat analysis by providing six integrated intelligence modules:

| Module | Purpose | Key Technologies |
|--------|---------|------------------|
| **URL Intelligence** | Classify phishing/malicious URLs | XGBoost, Char-CNN, Threat Intel |
| **Message Intelligence** | Detect phishing emails/SMS | DistilBERT, TF-IDF, NER, LIME |
| **Transaction Intelligence** | Find anomalous financial activity | Isolation Forest, XGBoost, Autoencoders |
| **Graph Intelligence** | Discover entity relationships | Neo4j, NetworkX, GDS (Louvain, PageRank) |
| **Risk Intelligence** | Aggregate evidence with uncertainty | Calibrated weighted aggregation |
| **Investigation Engine** | Case management & reporting | PDF/JSON reports, timeline, audit |

---

## 🏗️ Architecture

```
┌─────────────────┐     ┌──────────────────┐     ┌─────────────────┐
│   React + TS    │────▶│    FastAPI       │────▶│  Intelligence   │
│   Frontend      │     │    Backend       │     │  Modules        │
└─────────────────┘     └────────┬─────────┘     └────────┬────────┘
                                 │                      │
                    ┌────────────┼────────────┐         │
                    ▼            ▼            ▼         ▼
               ┌─────────┐ ┌──────────┐ ┌────────┐ ┌──────────┐
               │PostgreSQL│ │  Neo4j   │ │ Redis  │ │  MLflow  │
               │(Relational)│ │ (Graph)  │ │(Cache/ │ │(Experim.)│
               └─────────┘ └──────────┘ │ Queue) │ └──────────┘
                                        └────────┘
```

**Key Architectural Decisions:**
- **Modular Monolith** - Single deployable unit with clear module boundaries
- **Polyglot Persistence** - PostgreSQL for relational, Neo4j for graph, Redis for cache/queue
- **Async Processing** - Celery for background analysis, threat intel ingestion
- **MLOps Native** - MLflow for experiment tracking, model versioning, drift monitoring
- **Security First** - SSRF protection, Argon2id, JWT rotation, RBAC, audit logging

---

## 🚀 Quick Start

### Prerequisites
- **Docker** 24+ and **Docker Compose** 2+
- **Git** for cloning
- **Make** (optional, for convenience commands)

### 1. Clone & Configure
```bash
git clone https://github.com/yourusername/SENTINEL.git
cd SENTINEL
cp .env.example .env
# Edit .env with your settings (secure passwords, API keys)
```

### 2. Start Infrastructure
```bash
docker-compose up -d
# Services: PostgreSQL:5432, Neo4j:7474, Redis:6379, MLflow:5000
```

### 3. Initialize Database
```bash
# Run migrations
docker-compose exec backend alembic upgrade head

# Create initial admin user
docker-compose exec backend python -m app.scripts.create_admin
```

### 4. Start Backend (Development)
```bash
cd backend
poetry install
poetry run uvicorn app.main:app --reload --port 8000
# API at http://localhost:8000
# Docs at http://localhost:8000/docs
```

### 5. Start Frontend (Development)
```bash
cd frontend
npm install
npm run dev
# UI at http://localhost:3000
```

---

## 📁 Repository Structure

```
SENTINEL/
├── backend/                 # FastAPI application
│   ├── app/
│   │   ├── api/            # API routes (v1)
│   │   ├── core/           # Config, security, database
│   │   ├── intelligence/   # 6 intelligence modules
│   │   ├── models/         # SQLAlchemy models
│   │   ├── schemas/        # Pydantic schemas
│   │   ├── services/       # Business logic
│   │   └── workers/        # Celery tasks
│   ├── tests/              # Backend tests
│   ├── pyproject.toml
│   └── Dockerfile
├── frontend/               # React + TypeScript
│   ├── src/
│   │   ├── components/     # Reusable UI components
│   │   ├── pages/          # Page components
│   │   ├── hooks/          # Custom React hooks
│   │   ├── services/       # API clients
│   │   ├── store/          # State management
│   │   └── styles/         # Tailwind + design system
│   ├── package.json
│   └── Dockerfile
├── intelligence/           # Shared intelligence module code
│   ├── url_engine/
│   ├── message_engine/
│   ├── transaction_engine/
│   ├── graph_engine/
│   └── risk_engine/
├── ml/                     # ML pipeline code
│   ├── datasets/           # Dataset downloaders/loaders
│   ├── preprocessing/      # Feature engineering
│   ├── training/           # Training scripts
│   ├── evaluation/         # Evaluation scripts
│   └── model_registry/     # Model packaging
├── data/                   # Data files (gitignored large files)
│   ├── samples/            # Sample data for testing
│   └── synthetic/          # Generated test data
├── infrastructure/         # Deployment configs
│   ├── docker/
│   ├── monitoring/         # Prometheus, Grafana dashboards
│   └── deployment/         # K8s/Render/Vercel configs
├── docs/                   # Documentation
│   ├── architecture/       # SRS, Architecture, Schemas, API
│   ├── research/           # ML research, datasets
│   ├── experiments/        # Experiment results
│   └── api/                # API documentation
├── tests/                  # Integration/E2E tests
├── docker-compose.yml
├── .env.example
├── Makefile
└── README.md
```

---

## 🔧 Configuration

Key environment variables (see `.env.example`):

```bash
# Database
DATABASE_URL=postgresql+asyncpg://user:pass@localhost:5432/sentinel
NEO4J_URI=bolt://localhost:7687
NEO4J_USER=neo4j
NEO4J_PASSWORD=password
REDIS_URL=redis://localhost:6379/0

# Auth
SECRET_KEY=your-secret-key-min-32-chars
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=15
REFRESH_TOKEN_EXPIRE_DAYS=7
ARGON2_MEMORY_COST=102400
ARGON2_TIME_COST=3
ARGON2_PARALLELISM=4

# MLflow
MLFLOW_TRACKING_URI=http://localhost:5000

# Threat Intel (optional)
PHISHTANK_API_KEY=your_key
OPENPHISH_FEED_URL=https://openphish.com/feed.txt
URLHAUS_FEED_URL=https://urlhaus.abuse.ch/downloads/csv/

# External APIs (optional)
VIRUSTOTAL_API_KEY=your_key
ABUSEIPDB_API_KEY=your_key
```

---

## 🧪 Testing

```bash
# Backend tests
cd backend
poetry run pytest --cov=app --cov-report=html

# Frontend tests
cd frontend
npm run test
npm run test:coverage

# Integration tests
docker-compose -f docker-compose.test.yml up --abort-on-container-exit
```

---

## 📊 Monitoring & Observability

- **Metrics**: Prometheus + Grafana (dashboards in `infrastructure/monitoring/`)
- **Logging**: Structured JSON logs (OpenTelemetry ready)
- **Tracing**: Jaeger/Tempo integration (configured)
- **ML Monitoring**: MLflow UI at `:5000`, Evidently drift reports

---

## 📚 Documentation

| Document | Description |
|----------|-------------|
| [SRS](docs/architecture/SRS.md) | Software Requirements Specification |
| [Architecture](docs/architecture/ARCHITECTURE.md) | System architecture & module design |
| [PostgreSQL Schema](docs/architecture/DATABASE_SCHEMA_POSTGRESQL.sql) | Relational database schema |
| [Neo4j Schema](docs/architecture/DATABASE_SCHEMA_NEO4J.md) | Graph database schema |
| [API Contracts](docs/api/API_CONTRACTS.md) | REST + WebSocket API specification |
| [ML Research](docs/research/ML_RESEARCH_STRATEGY.md) | ML methodology & experiment plans |
| [Roadmap](docs/architecture/DEVELOPMENT_ROADMAP.md) | 20-week development plan |
| [Risk Assessment](docs/architecture/RISK_ASSESSMENT.md) | Technical & security risks |

---

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit changes (`git commit -m 'Add amazing feature'`)
4. Push to branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

**Development Standards:**
- Code style: Ruff + Black (Python), ESLint + Prettier (TS)
- Type hints required (MyPy strict)
- Tests required for new features (≥80% coverage)
- Conventional commits (`feat:`, `fix:`, `docs:`, etc.)

---

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

---

## 🙏 Acknowledgments

- **Datasets**: PhishTank, OpenPhish, URLhaus, IEEE-CIS, Nazario, SpamAssassin
- **Libraries**: FastAPI, SQLAlchemy, Neo4j, Celery, MLflow, Evidently, React Flow
- **Research**: Papers on URL phishing detection, email phishing NLP, transaction anomaly detection

---

## 📞 Contact

**Author**: Ayush P G  
**Project**: BTech CSE Portfolio Project  
**GitHub**: [yourusername/SENTINEL](https://github.com/yourusername/SENTINEL)

---

> **Disclaimer**: SENTINEL is a defensive security analysis platform. It is designed for authorized security testing, threat intelligence, and educational purposes. Never use against systems you don't own or have explicit permission to test.