"""
Celery Application Configuration
Async task processing for analysis, graph ingestion, threat intel.
"""
from celery import Celery
from celery.schedules import crontab

from app.core.config import settings

# Create Celery app
celery_app = Celery(
    "sentinel",
    broker=settings.CELERY_BROKER_URL,
    backend=settings.CELERY_RESULT_BACKEND,
    include=[
        "app.workers.analysis_tasks",
        "app.workers.graph_tasks",
        "app.workers.threat_intel_tasks",
        "app.workers.report_tasks",
        "app.workers.maintenance_tasks",
    ],
)

# Celery configuration
celery_app.conf.update(
    # Serialization
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],

    # Timezone
    timezone="UTC",
    enable_utc=True,

    # Task routing
    task_routes={
        "app.workers.analysis_tasks.*": {"queue": "analysis"},
        "app.workers.graph_tasks.*": {"queue": "graph"},
        "app.workers.threat_intel_tasks.*": {"queue": "threat_intel"},
        "app.workers.report_tasks.*": {"queue": "reporting"},
        "app.workers.maintenance_tasks.*": {"queue": "maintenance"},
    },

    # Worker settings
    worker_prefetch_multiplier=4,
    task_acks_late=True,
    worker_max_tasks_per_child=1000,

    # Result backend
    result_expires=86400,  # 24 hours
    result_compression="gzip",

    # Task execution
    task_soft_time_limit=300,  # 5 minutes
    task_time_limit=360,       # 6 minutes

    # Beat schedule
    beat_schedule={
        "poll-phishtank": {
            "task": "app.workers.threat_intel_tasks.poll_phishtank",
            "schedule": crontab(minute="*/15"),
        },
        "poll-openphish": {
            "task": "app.workers.threat_intel_tasks.poll_openphish",
            "schedule": crontab(minute="*/30"),
        },
        "poll-urlhaus": {
            "task": "app.workers.threat_intel_tasks.poll_urlhaus",
            "schedule": crontab(minute=0, hour="*"),
        },
        "compute-graph-analytics": {
            "task": "app.workers.graph_tasks.compute_graph_analytics",
            "schedule": crontab(hour=2, minute=0),
        },
        "check-data-drift": {
            "task": "app.workers.maintenance_tasks.check_data_drift",
            "schedule": crontab(hour=3, minute=0),
        },
        "cleanup-expired-indicators": {
            "task": "app.workers.maintenance_tasks.cleanup_expired_indicators",
            "schedule": crontab(hour=4, minute=0),
        },
        "retrain-models-check": {
            "task": "app.workers.maintenance_tasks.retrain_models_check",
            "schedule": crontab(day_of_week=1, hour=1, minute=0),
        },
    },

    # Monitoring
    worker_send_task_events=True,
    task_send_sent_event=True,
)

# Auto-discover tasks
celery_app.autodiscover_tasks()


@celery_app.task(bind=True, ignore_result=True)
def debug_task(self):
    """Debug task for testing."""
    print(f"Request: {self.request!r}")