"""
Pydantic schemas for API request/response validation.

These models define the structure of data exchanged through the API.
"""

from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, Field


# ============== Request Schemas ==============

class UserContext(BaseModel):
    """Optional user context for personalized explanations."""
    age: Optional[int] = Field(None, ge=0, le=150, description="User's age")
    conditions: Optional[List[str]] = Field(
        default=None, 
        description="List of medical conditions (e.g., ['hypertension', 'diabetes'])"
    )


class CheckInteractionRequest(BaseModel):
    """Request body for checking drug interactions."""
    drug1: str = Field(..., min_length=1, max_length=255, description="First drug name")
    drug2: str = Field(..., min_length=1, max_length=255, description="Second drug name")
    user_context: Optional[UserContext] = Field(
        default=None, 
        description="Optional user context for personalized explanations"
    )
    
    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "drug1": "Advil",
                    "drug2": "Lisinopril",
                    "user_context": {
                        "age": 65,
                        "conditions": ["hypertension", "arthritis"]
                    }
                }
            ]
        }
    }


class DrugSearchRequest(BaseModel):
    """Request for drug name autocomplete."""
    query: str = Field(..., min_length=1, max_length=100, description="Search query")
    limit: int = Field(default=10, ge=1, le=50, description="Maximum results to return")


# ============== Response Schemas ==============

class DrugInfo(BaseModel):
    """Information about a single drug."""
    input: str = Field(..., description="Original drug name entered by user")
    normalized: Optional[str] = Field(None, description="Normalized/generic drug name")
    found: bool = Field(default=True, description="Whether the drug was found in database")


class InteractionInfo(BaseModel):
    """Information about the drug interaction."""
    found: bool = Field(..., description="Whether an interaction was found")
    severity: Optional[str] = Field(
        None, 
        description="Severity level: major, moderate, minor, or none"
    )
    fda_description: Optional[str] = Field(
        None, 
        description="Original FDA description of the interaction"
    )
    ai_explanation: Optional[str] = Field(
        None, 
        description="Plain language AI-generated explanation"
    )


class DrugsResponse(BaseModel):
    """Drug information in the response."""
    drug1: DrugInfo
    drug2: DrugInfo


class CheckInteractionResponse(BaseModel):
    """Response for drug interaction check."""
    success: bool = Field(..., description="Whether the request was successful")
    drugs: DrugsResponse = Field(..., description="Information about the drugs checked")
    interaction: InteractionInfo = Field(..., description="Interaction details")
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    processing_time_ms: float = Field(..., description="Processing time in milliseconds")
    
    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "success": True,
                    "drugs": {
                        "drug1": {"input": "Advil", "normalized": "Ibuprofen", "found": True},
                        "drug2": {"input": "Lisinopril", "normalized": "Lisinopril", "found": True}
                    },
                    "interaction": {
                        "found": True,
                        "severity": "moderate",
                        "fda_description": "NSAIDs may reduce the antihypertensive effect...",
                        "ai_explanation": "Taking Advil with your blood pressure medicine..."
                    },
                    "timestamp": "2026-01-27T10:30:00",
                    "processing_time_ms": 2340.5
                }
            ]
        }
    }


class DrugSuggestion(BaseModel):
    """A single drug suggestion for autocomplete."""
    name: str = Field(..., description="Drug name")
    generic_name: Optional[str] = Field(None, description="Generic name if different")
    category: Optional[str] = Field(None, description="Drug category")


class DrugSearchResponse(BaseModel):
    """Response for drug search/autocomplete."""
    query: str = Field(..., description="Original search query")
    suggestions: List[DrugSuggestion] = Field(
        default=[], 
        description="List of matching drug suggestions"
    )
    total: int = Field(..., description="Total number of matches")


class HistoryItem(BaseModel):
    """A single item in the check history."""
    id: int
    drug1: str
    drug1_normalized: Optional[str] = None
    drug2: str
    drug2_normalized: Optional[str] = None
    interaction_found: bool
    severity: Optional[str]
    checked_at: datetime


class HistoryResponse(BaseModel):
    """Response for check history."""
    items: List[HistoryItem] = Field(default=[], description="List of history items")
    total: int = Field(..., description="Total number of items")
    page: int = Field(default=1, description="Current page")
    page_size: int = Field(default=10, description="Items per page")


class StatsResponse(BaseModel):
    """Response for statistics endpoint."""
    total_checks: int = Field(..., description="Total number of interaction checks")
    interactions_found: int = Field(..., description="Number of checks with interactions found")
    severity_breakdown: dict = Field(
        default={},
        description="Breakdown of checks by severity level"
    )
    avg_processing_time_ms: float = Field(
        default=0.0,
        description="Average processing time in milliseconds"
    )
    most_checked_drugs: List[dict] = Field(
        default=[], 
        description="Most frequently checked drugs"
    )


class HealthResponse(BaseModel):
    """Response for health check endpoint."""
    status: str = Field(..., description="Service status")
    version: str = Field(..., description="API version")
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    database: str = Field(default="connected", description="Database connection status")
    llm_provider: str = Field(..., description="Current LLM provider")


class ErrorResponse(BaseModel):
    """Standard error response."""
    success: bool = Field(default=False)
    error: str = Field(..., description="Error message")
    detail: Optional[str] = Field(None, description="Detailed error information")
    timestamp: datetime = Field(default_factory=datetime.utcnow)
