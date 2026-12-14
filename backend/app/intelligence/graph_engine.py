"""
Graph Intelligence Engine
Entity ingestion, relationship management, graph analytics.
"""
import asyncio
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Set
from uuid import UUID

from app.intelligence.base import GraphEntities
from app.core.database import get_neo4j_session
from neo4j import AsyncSession


class GraphEngine:
    """Graph intelligence engine for entity relationship management."""

    def __init__(self):
        self._driver = None

    async def _get_session(self) -> AsyncSession:
        """Get Neo4j session."""
        from app.core.database import get_neo4j_driver
        driver = await get_neo4j_driver()
        return driver.session(database="neo4j")

    async def ingest_entities(self, entities: GraphEntities, case_id: Optional[str] = None) -> Dict[str, int]:
        """Ingest entities and relationships into Neo4j."""
        if not entities.nodes and not entities.relationships:
            return {"nodes_created": 0, "relationships_created": 0}

        session = await self._get_session()
        nodes_created = 0
        relationships_created = 0

        try:
            # Create nodes
            for node in entities.nodes:
                await self._create_or_update_node(session, node)
                nodes_created += 1

            # Create relationships
            for rel in entities.relationships:
                await self._create_relationship(session, rel)
                relationships_created += 1

            # Link to case if provided
            if case_id:
                await self._link_to_case(session, entities, case_id)

            return {
                "nodes_created": nodes_created,
                "relationships_created": relationships_created,
            }

        finally:
            await session.close()

    async def _create_or_update_node(self, session: AsyncSession, node: Dict[str, Any]) -> None:
        """Create or update a node in Neo4j."""
        node_type = node.get("type", "Unknown")
        node_id = node.get("id", "")
        properties = node.get("properties", {})

        if not node_id:
            return

        # Build Cypher query
        query = f"""
        MERGE (n:{node_type} {{id: $id}})
        SET n += $properties
        SET n.updated_at = datetime()
        RETURN n
        """

        await session.run(query, id=node_id, properties=properties)

    async def _create_relationship(self, session: AsyncSession, rel: Dict[str, Any]) -> None:
        """Create a relationship between two nodes."""
        source_id = rel.get("source", "")
        target_id = rel.get("target", "")
        rel_type = rel.get("type", "RELATED_TO")
        properties = rel.get("properties", {})

        if not source_id or not target_id:
            return

        query = f"""
        MATCH (a {{id: $source_id}}), (b {{id: $target_id}})
        MERGE (a)-[r:{rel_type}]->(b)
        SET r += $properties
        SET r.updated_at = datetime()
        RETURN r
        """

        await session.run(query, source_id=source_id, target_id=target_id, properties=properties)

    async def _link_to_case(self, session: AsyncSession, entities: GraphEntities, case_id: str) -> None:
        """Link all entities to a case."""
        query = """
        MERGE (c:Case {case_number: $case_id})
        WITH c
        UNWIND $entity_ids AS eid
        MATCH (e {id: eid})
        MERGE (e)-[:OBSERVED_IN {case_number: $case_id, timestamp: datetime()}]->(c)
        """

        entity_ids = [node.get("id") for node in entities.nodes if node.get("id")]
        if entity_ids:
            await session.run(query, case_id=case_id, entity_ids=entity_ids)

    async def get_neighbors(
        self,
        node_id: str,
        depth: int = 1,
        relationship_types: Optional[List[str]] = None,
        node_types: Optional[List[str]] = None,
        limit: int = 100
    ) -> Dict[str, Any]:
        """Get neighbors of a node up to specified depth."""
        session = await self._get_session()

        try:
            rel_filter = ""
            if relationship_types:
                rel_filter = "|".join(relationship_types)

            node_filter = ""
            if node_types:
                node_filter = ":" + ":".join(node_types)

            query = f"""
            MATCH (n {{id: $node_id}})
            CALL apoc.path.subgraphAll(n, {{
                maxLevel: $depth,
                relationshipFilter: $rel_filter,
                labelFilter: $node_filter,
                limit: $limit
            }})
            YIELD nodes, relationships
            RETURN nodes, relationships
            """

            result = await session.run(
                query,
                node_id=node_id,
                depth=depth,
                rel_filter=rel_filter or "",
                node_filter=node_filter or "",
                limit=limit
            )

            record = await result.single()
            if not record:
                return {"nodes": [], "relationships": []}

            return {
                "nodes": [dict(node) for node in record["nodes"]],
                "relationships": [dict(rel) for rel in record["relationships"]]
            }

        finally:
            await session.close()

    async def search(
        self,
        query: str,
        node_types: Optional[List[str]] = None,
        limit: int = 20,
        fuzzy: bool = True
    ) -> List[Dict[str, Any]]:
        """Search nodes by query string."""
        session = await self._get_session()

        try:
            label_filter = ""
            if node_types:
                label_filter = ":" + ":".join(node_types)

            if fuzzy:
                search_query = f"*{query}*"
            else:
                search_query = query

            cypher = f"""
            CALL db.index.fulltext.queryNodes('entitySearch', $query)
            YIELD node, score
            RETURN node, score
            ORDER BY score DESC
            LIMIT $limit
            """

            result = await session.run(cypher, query=search_query, limit=limit)
            records = await result.values()

            return [
                {"node": dict(record[0]), "score": record[1]}
                for record in records
            ]

        finally:
            await session.close()

    async def find_path(
        self,
        source_id: str,
        target_id: str,
        max_depth: int = 4,
        relationship_types: Optional[List[str]] = None,
        algorithm: str = "shortest"
    ) -> Dict[str, Any]:
        """Find path between two nodes."""
        session = await self._get_session()

        try:
            rel_filter = ""
            if relationship_types:
                rel_filter = "|".join(relationship_types)

            if algorithm == "shortest":
                query = f"""
                MATCH (source {{id: $source_id}}), (target {{id: $target_id}})
                MATCH path = shortestPath((source)-[:{rel_filter}*1..{max_depth}]-(target))
                RETURN path
                LIMIT 10
                """
            else:
                query = f"""
                MATCH (source {{id: $source_id}}), (target {{id: $target_id}})
                MATCH path = (source)-[:{rel_filter}*1..{max_depth}]-(target)
                RETURN path
                LIMIT 20
                """

            result = await session.run(
                query,
                source_id=source_id,
                target_id=target_id
            )

            records = await result.values()
            paths = []

            for record in records:
                path = record[0]
                paths.append({
                    "nodes": [dict(node) for node in path.nodes],
                    "relationships": [dict(rel) for rel in path.relationships],
                    "length": len(path.relationships)
                })

            return {"paths": paths}

        finally:
            await session.close()

    async def get_clusters(
        self,
        algorithm: str = "louvain",
        min_size: int = 3,
        min_risk_score: float = 0.0,
        limit: int = 50
    ) -> List[Dict[str, Any]]:
        """Get detected clusters in the graph."""
        session = await self._get_session()

        try:
            # This would use GDS algorithms
            # For now, return placeholder
            query = """
            MATCH (n)
            WHERE n.risk_score IS NOT NULL AND n.risk_score >= $min_risk
            WITH n.risk_score AS risk, labels(n)[0] AS type, count(*) as cnt
            RETURN type, cnt, avg(risk) as avg_risk
            ORDER BY avg_risk DESC
            LIMIT $limit
            """

            result = await session.run(query, min_risk=min_risk_score, limit=limit)
            records = await result.values()

            return [
                {
                    "entity_type": record[0],
                    "count": record[1],
                    "avg_risk_score": record[2]
                }
                for record in records
            ]

        finally:
            await session.close()

    async def compute_analytics(self) -> Dict[str, Any]:
        """Run graph analytics (PageRank, Louvain, Betweenness)."""
        session = await self._get_session()

        try:
            results = {}

            # PageRank
            try:
                await session.run("""
                    CALL gds.pageRank.write('entity-graph', {{
                        writeProperty: 'pagerank_score',
                        relationshipTypes: ['RESOLVES_TO', 'CONNECTED_TO', 'CONTAINS', 'ASSOCIATED_WITH', 'TRANSFERS_TO'],
                        nodeLabels: ['URL', 'Domain', 'IPAddress', 'Indicator', 'Email', 'FileHash', 'Account', 'Transaction'],
                        dampingFactor: 0.85,
                        maxIterations: 20
                    }})
                """)
                results["pagerank"] = "completed"
            except Exception as e:
                results["pagerank"] = f"failed: {str(e)}"

            # Louvain Community Detection
            try:
                await session.run("""
                    CALL gds.louvain.write('entity-graph', {{
                        writeProperty: 'community_id',
                        relationshipTypes: ['ASSOCIATED_WITH', 'CONNECTED_TO', 'RESOLVES_TO'],
                        nodeLabels: ['URL', 'Domain', 'IPAddress', 'Indicator', 'Email', 'FileHash']
                    }})
                """)
                results["louvain"] = "completed"
            except Exception as e:
                results["louvain"] = f"failed: {str(e)}"

            # Betweenness Centrality
            try:
                await session.run("""
                    CALL gds.betweenness.write('entity-graph', {{
                        writeProperty: 'betweenness_score',
                        relationshipTypes: ['ASSOCIATED_WITH', 'CONNECTED_TO'],
                        nodeLabels: ['URL', 'Domain', 'IPAddress', 'Indicator']
                    }})
                """)
                results["betweenness"] = "completed"
            except Exception as e:
                results["betweenness"] = f"failed: {str(e)}"

            return results

        finally:
            await session.close()