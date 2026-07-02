"""
API routes for MediSafe AI MVP.

Contains all endpoint definitions for the drug interaction checker.
Uses real FDA/RxNorm APIs and LLM service for explanations.
"""

from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
import logging

from app.database import get_db, InteractionCheck
from app.models.schemas import (
    CheckInteractionRequest,
    CheckInteractionResponse,
    DrugSearchResponse,
    DrugSuggestion,
    HistoryResponse,
    HistoryItem,
    StatsResponse,
    ErrorResponse,
    DrugsResponse,
    DrugInfo,
    InteractionInfo,
)
from app.config import settings
from app.services.drug_service import drug_service
from app.services.llm_service import llm_service
from app.services.shared.drug_data import get_common_drugs_for_search

logger = logging.getLogger(__name__)

# Create router
router = APIRouter(prefix="/api", tags=["Drug Interactions"])


@router.post(
    "/check",
    response_model=CheckInteractionResponse,
    responses={
        400: {"model": ErrorResponse, "description": "Invalid request"},
        500: {"model": ErrorResponse, "description": "Server error"},
    },
    summary="Check drug interaction",
    description="Check for interactions between two drugs and get an AI-powered explanation.",
)
async def check_interaction(
    request: CheckInteractionRequest,
    db: AsyncSession = Depends(get_db),
):
    """
    Check for drug interactions between two medications.
    
    This endpoint:
    1. Normalizes drug names via RxNorm API (brand → generic)
    2. Checks OpenFDA database for interactions
    3. Generates an AI explanation in plain language
    4. Saves the check to history
    """
    import time
    start_time = time.time()
    
    try:
        # Step 1 & 2: Check interaction (includes normalization)
        logger.info(f"Checking interaction: {request.drug1} + {request.drug2}")
        result = await drug_service.check_interaction(request.drug1, request.drug2)
        
        drug1_info = result["drug1"]
        drug2_info = result["drug2"]
        interaction_data = result["interaction"]
        
        # Step 3: Generate AI explanation
        logger.info(f"Generating explanation for severity: {interaction_data.get('severity', 'unknown')}")
        ai_explanation = await llm_service.generate_explanation(
            drug1_info["normalized"],
            drug2_info["normalized"],
            interaction_data
        )
        
        # Build response
        interaction = InteractionInfo(
            found=interaction_data.get("found", False),
            severity=interaction_data.get("severity", "none"),
            fda_description=interaction_data.get("description"),
            ai_explanation=ai_explanation,
        )
        
        processing_time = (time.time() - start_time) * 1000
        
        # Step 4: Save to database
        check_record = InteractionCheck(
            drug1_input=request.drug1,
            drug1_normalized=drug1_info["normalized"],
            drug2_input=request.drug2,
            drug2_normalized=drug2_info["normalized"],
            interaction_found=interaction.found,
            severity=interaction.severity,
            fda_description=interaction.fda_description,
            ai_explanation=interaction.ai_explanation,
            processing_time_ms=processing_time,
        )
        db.add(check_record)
        await db.commit()
        
        logger.info(f"Check completed in {processing_time:.2f}ms")
        
        return CheckInteractionResponse(
            success=True,
            drugs=DrugsResponse(
                drug1=DrugInfo(
                    input=request.drug1,
                    normalized=drug1_info["normalized"],
                    found=drug1_info.get("found", True),
                ),
                drug2=DrugInfo(
                    input=request.drug2,
                    normalized=drug2_info["normalized"],
                    found=drug2_info.get("found", True),
                ),
            ),
            interaction=interaction,
            processing_time_ms=processing_time,
        )
        
    except Exception as e:
        logger.error(f"Error checking interaction: {e}")
        raise HTTPException(status_code=500, detail=f"Error processing request: {str(e)}")


@router.get(
    "/drugs/search",
    response_model=DrugSearchResponse,
    summary="Search for drugs",
    description="Search for drugs by name for autocomplete functionality.",
)
async def search_drugs(
    q: str = Query(..., min_length=1, max_length=100, description="Search query"),
    limit: int = Query(default=10, ge=1, le=50, description="Maximum results"),
):
    """
    Search for drugs by name.
    
    Returns matching drug suggestions for autocomplete.
    """
    common_drugs = get_common_drugs_for_search()
    
    # Filter by query (case-insensitive)
    query_lower = q.lower()
    matches = [
        drug for drug in common_drugs
        if query_lower in drug["name"].lower() or query_lower in drug["generic"].lower()
    ]
    
    # Limit results
    matches = matches[:limit]
    
    suggestions = [
        DrugSuggestion(
            name=drug["name"],
            generic_name=drug["generic"] if drug["name"] != drug["generic"] else None,
            category=drug["category"],
        )
        for drug in matches
    ]
    
    return DrugSearchResponse(
        query=q,
        suggestions=suggestions,
        total=len(suggestions),
    )


@router.get(
    "/history",
    response_model=HistoryResponse,
    summary="Get check history",
    description="Retrieve history of recent drug interaction checks.",
)
async def get_history(
    limit: int = Query(default=20, ge=1, le=100, description="Maximum results"),
    db: AsyncSession = Depends(get_db),
):
    """
    Get recent interaction check history.
    
    Returns the most recent checks with their results.
    """
    result = await db.execute(
        select(InteractionCheck)
        .order_by(InteractionCheck.created_at.desc())
        .limit(limit)
    )
    checks = result.scalars().all()
    
    items = [
        HistoryItem(
            id=check.id,
            drug1=check.drug1_input,
            drug1_normalized=check.drug1_normalized,
            drug2=check.drug2_input,
            drug2_normalized=check.drug2_normalized,
            severity=check.severity,
            interaction_found=check.interaction_found,
            checked_at=check.created_at,
        )
        for check in checks
    ]
    
    return HistoryResponse(items=items, total=len(items))


@router.get(
    "/stats",
    response_model=StatsResponse,
    summary="Get statistics",
    description="Get overall statistics about drug interaction checks.",
)
async def get_stats(db: AsyncSession = Depends(get_db)):
    """
    Get aggregated statistics.
    
    Returns:
    - Total checks performed
    - Count of interactions found
    - Breakdown by severity
    - Average processing time
    """
    # Total checks
    total_result = await db.execute(select(func.count(InteractionCheck.id)))
    total_checks = total_result.scalar() or 0
    
    # Interactions found
    found_result = await db.execute(
        select(func.count(InteractionCheck.id))
        .where(InteractionCheck.interaction_found == True)
    )
    interactions_found = found_result.scalar() or 0
    
    # Severity breakdown
    severity_result = await db.execute(
        select(InteractionCheck.severity, func.count(InteractionCheck.id))
        .group_by(InteractionCheck.severity)
    )
    severity_breakdown = {row[0]: row[1] for row in severity_result.all()}
    
    # Average processing time
    avg_result = await db.execute(
        select(func.avg(InteractionCheck.processing_time_ms))
    )
    avg_time = avg_result.scalar() or 0.0
    
    return StatsResponse(
        total_checks=total_checks,
        interactions_found=interactions_found,
        severity_breakdown=severity_breakdown,
        avg_processing_time_ms=round(avg_time, 2),
    )


@router.get(
    "/health",
    summary="API Health Check",
    description="Check if the API is healthy and responsive.",
)
async def api_health():
    """Simple health check for the API router."""
    return {
        "status": "healthy",
        "api_version": "1.0",
        "llm_provider": settings.llm_provider
    }
