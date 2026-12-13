"""
Graph Schemas
Request/response models for graph exploration endpoints.
"""
from typing import Optional, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class GraphNodeProperties(BaseModel):
    """Node properties - flexible for different entity types."""
    pass  # Module-specific


class GraphNodeResponse(BaseModel):
    """Graph node response."""
    id: str
    type: str
    label: str
    properties: dict
    cases: list[str] = []

    model_config = ConfigDict(from_attributes=True)


class GraphEdgeResponse(BaseModel):
    """Graph edge response."""
    id: str
    type: str
    source: str
    target: str
    properties: dict

    model_config = ConfigDict(from_attributes=True)


class GraphSearchRequest(BaseModel):
    """Graph search request."""
    query: str = Field(..., min_length=1)
    node_types: Optional[list[str]] = None
    limit: int = Field(20, ge=1, le=100)
    fuzzy: bool = True


class GraphSearchResponse(BaseModel):
    """Graph search response."""
    nodes: list[GraphNodeResponse]


class GraphPathRequest(BaseModel):
    """Graph path finding request."""
    source: str
    target: str
    max_depth: int = Field(4, ge=1, le=10)
    relationship_types: Optional[list[str]] = None
    algorithm: Literal["shortest", "all"] = "shortest"


class GraphPathResponse(BaseModel):
    """Graph path finding response."""
    paths: list[dict]


class GraphNeighborsRequest(BaseModel):
    """Graph neighbors request."""
    depth: int = Field(1, ge=1, le=3)
    relationship_types: Optional[list[str]] = None
    node_types: Optional[list[str]] = None
    limit: int = Field(100, ge=1, le=500)


class GraphNeighborsResponse(BaseModel):
    """Graph neighbors response."""
    nodes: list[GraphNodeResponse]
    edges: list[GraphEdgeResponse]


class GraphClusterResponse(BaseModel):
    """Graph cluster response."""
    cluster_id: int
    size: int
    avg_risk_score: float
    entity_types: dict[str, int]
    top_indicators: list[str]
    cases: list[str]
    representative_entities: list[str]

    model_config = ConfigDict(from_attributes=True)