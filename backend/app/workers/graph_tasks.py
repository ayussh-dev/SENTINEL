"""
Graph Analytics Celery Tasks
Graph algorithms: Louvain, PageRank, Betweenness, etc.
"""
import asyncio
from datetime import datetime, timezone

from celery import shared_task
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_neo4j_driver
from app.intelligence.graph_engine import GraphEngine


@shared_task(bind=True, max_retries=2, default_retry_delay=300)
def compute_graph_analytics_task(self):
    """Run graph analytics algorithms (Louvain, PageRank, Betweenness)."""
    return asyncio.run(_compute_graph_analytics_async())


async def _compute_graph_analytics_async():
    """Run all graph analytics algorithms."""
    engine = GraphEngine()
    results = await engine.compute_analytics()
    return {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "algorithms": results,
    }


@shared_task(bind=True, max_retries=2, default_retry_delay=60)
def ingest_entities_task(self, nodes: list, relationships: list, case_id: str | None = None):
    """Ingest entities and relationships into Neo4j."""
    return asyncio.run(_ingest_entities_async(nodes, relationships, case_id))


async def _ingest_entities_async(nodes: list, relationships: list, case_id: str | None = None):
    """Ingest entities and relationships."""
    from app.intelligence.base import GraphEntities

    entities = GraphEntities(nodes=nodes, relationships=relationships)
    engine = GraphEngine()
    result = await engine.ingest_entities(entities, case_id=case_id)
    return result


@shared_task(bind=True, max_retries=2, default_retry_delay=60)
def link_case_entities_task(self, case_id: str, entity_ids: list):
    """Link entities to a case."""
    return asyncio.run(_link_case_entities_async(case_id, entity_ids))


async def _link_case_entities_async(case_id: str, entity_ids: list):
    """Link entities to a case."""
    from app.core.database import get_neo4j_driver

    driver = await get_neo4j_driver()
    session = driver.session(database="neo4j")

    try:
        query = """
        MATCH (c:Case {case_number: $case_id})
        WITH c
        UNWIND $entity_ids AS eid
        MATCH (e {id: eid})
        MERGE (e)-[:OBSERVED_IN {case_number: $case_id, timestamp: datetime()}]->(c)
        """

        await session.run(query, case_id=case_id, entity_ids=entity_ids)
        return {"case_id": case_id, "linked_count": len(entity_ids)}

    finally:
        await session.close()


@shared_task(bind=True, max_retries=2, default_retry_delay=60)
def find_path_task(self, source_id: str, target_id: str, max_depth: int = 4, relationship_types: list | None = None):
    """Find path between two nodes."""
    return asyncio.run(_find_path_async(source_id, target_id, max_depth, relationship_types))


async def _find_path_async(source_id: str, target_id: str, max_depth: int = 4, relationship_types: list | None = None):
    """Find path between nodes."""
    engine = GraphEngine()
    return await engine.find_path(source_id, target_id, max_depth, relationship_types)


@shared_task(bind=True, max_retries=2, default_retry_delay=60)
def get_neighbors_task(self, node_id: str, depth: int = 1, relationship_types: list | None = None, node_types: list | None = None, limit: int = 100):
    """Get neighbors of a node."""
    return asyncio.run(_get_neighbors_async(node_id, depth, relationship_types, node_types, limit))


async def _get_neighbors_async(node_id: str, depth: int = 1, relationship_types: list | None = None, node_types: list | None = None, limit: int = 100):
    """Get neighbors of a node."""
    engine = GraphEngine()
    return await engine.get_neighbors(node_id, depth, relationship_types, node_types, limit)


@shared_task(bind=True, max_retries=2, default_retry_delay=60)
def search_graph_task(self, query: str, node_types: list | None = None, limit: int = 20, fuzzy: bool = True):
    """Search graph nodes."""
    return asyncio.run(_search_graph_async(query, node_types, limit, fuzzy))


async def _search_graph_async(query: str, node_types: list | None = None, limit: int = 20, fuzzy: bool = True):
    """Search graph nodes."""
    engine = GraphEngine()
    return await engine.search(query, node_types, limit, fuzzy)


@shared_task(bind=True, max_retries=2, default_retry_delay=60)
def get_clusters_task(self, algorithm: str = "louvain", min_size: int = 3, min_risk_score: float = 0.0, limit: int = 50):
    """Get detected clusters."""
    return asyncio.run(_get_clusters_async(algorithm, min_size, min_risk_score, limit))


async def _get_clusters_async(algorithm: str = "louvain", min_size: int = 3, min_risk_score: float = 0.0, limit: int = 50):
    """Get detected clusters."""
    engine = GraphEngine()
    return await engine.get_clusters(algorithm, min_size, min_risk_score, limit)