from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field

class ConfidenceScore(BaseModel):
    score: float = Field(..., description="0.0 to 1.0 confidence score")
    evidence: List[str] = Field(default_factory=list, description="Raw facts supporting the inference")
    explanation: str = Field(..., description="Human-readable reasoning")
    assumptions: List[str] = Field(default_factory=list, description="Assumptions made to reach this conclusion")
    alternative_interpretations: Optional[List[str]] = Field(default=None, description="Alternatives if score < 0.8")

class InferredProperty(BaseModel):
    value: Any
    confidence: ConfidenceScore

class FieldInfo(BaseModel):
    name: str
    path: str
    types: Dict[str, int]
    nullable_pct: float
    is_array: bool
    is_nested: bool
    sample_values: List[Any]
    is_potential_id: bool
    is_potential_pii: InferredProperty
    enum_values: Optional[InferredProperty] = None

class CollectionSchema(BaseModel):
    name: str
    database: str
    document_count: int
    sampled_count: int
    fields: List[FieldInfo]
    consistency_score: float
    avg_doc_size_bytes: int
    indexes: List[Dict[str, Any]]
    inferred_purpose: InferredProperty
    inferred_entity: InferredProperty
    lifecycle_pattern: InferredProperty
    timestamps: Dict[str, str]

class Relationship(BaseModel):
    source_collection: str
    source_field: str
    target_collection: str
    target_field: str
    confidence: ConfidenceScore
    match_count: int
    relationship_type: InferredProperty
    inferred_label: str

class HealthReport(BaseModel):
    score: int
    grade: str
    deductions: List[Dict[str, Any]]
    recommendations: List[str]

class Insight(BaseModel):
    category: str
    severity: str  # "info", "warning", "critical"
    confidence: float
    title: str
    evidence: List[str]
    explanation: str
    affected_collections: List[str]
    recommendation: Optional[str] = None

class ReverseEngineerReport(BaseModel):
    application_type: InferredProperty
    er_diagram_mermaid: str
    dependency_graph_mermaid: str
    architecture_explanation: str
    onboarding_summary: str
    business_entities: List[Dict[str, Any]]
    lifecycle_flows: List[Dict[str, Any]]

class DatabaseProfile(BaseModel):
    name: str
    analysis_mode: str
    collections: List[CollectionSchema]
    relationships: List[Relationship]
    health: HealthReport
    insights: List[Insight]
    reverse_engineer: ReverseEngineerReport
    timestamp: str
    analysis_duration_seconds: float
    fingerprint: str

class ExecutionSummary(BaseModel):
    success: bool
    execution_time: float
    cache_used: bool
    cache_reason: str
    cache_age: str = ""
    cache_ttl_remaining: str = ""
    analysis_mode: str
    collections_analyzed: int
    documents_sampled: int
    health_score: Optional[int] = None
    run_directory: str = ""
    summary: str
    findings: List[Any]
    recommendations: List[str]
    generated_files: List[str]
    metadata: Dict[str, Any]
