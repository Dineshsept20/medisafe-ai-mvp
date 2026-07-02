"""
API routes for MediSafe AI MVP.

Contains all endpoint definitions for the drug interaction checker.
Uses real FDA/RxNorm APIs and LLM service for explanations.
"""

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
        
        # Log any API errors from upstream services
        if interaction_data.get("api_error"):
            logger.warning(f"Interaction check used fallback: {interaction_data['api_error']}")
        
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
        try:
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
        except Exception as db_err:
            logger.error(f"Failed to save interaction check to database: {db_err}")
            # Don't fail the request just because history couldn't be saved
            await db.rollback()
        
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
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error checking interaction: {e}", exc_info=True)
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
    # Comprehensive drug database for autocomplete
    common_drugs = [
        {"name": "Acetaminophen", "generic": "Acetaminophen", "category": "Pain Relief"},
        {"name": "Tylenol", "generic": "Acetaminophen", "category": "Pain Relief"},
        {"name": "Ibuprofen", "generic": "Ibuprofen", "category": "Pain Relief/Anti-inflammatory"},
        {"name": "Advil", "generic": "Ibuprofen", "category": "Pain Relief/Anti-inflammatory"},
        {"name": "Motrin", "generic": "Ibuprofen", "category": "Pain Relief/Anti-inflammatory"},
        {"name": "Aspirin", "generic": "Aspirin", "category": "Pain Relief/Blood Thinner"},
        {"name": "Bayer", "generic": "Aspirin", "category": "Pain Relief/Blood Thinner"},
        {"name": "Lisinopril", "generic": "Lisinopril", "category": "Blood Pressure (ACE Inhibitor)"},
        {"name": "Zestril", "generic": "Lisinopril", "category": "Blood Pressure (ACE Inhibitor)"},
        {"name": "Prinivil", "generic": "Lisinopril", "category": "Blood Pressure (ACE Inhibitor)"},
        {"name": "Warfarin", "generic": "Warfarin", "category": "Blood Thinner"},
        {"name": "Coumadin", "generic": "Warfarin", "category": "Blood Thinner"},
        {"name": "Jantoven", "generic": "Warfarin", "category": "Blood Thinner"},
        {"name": "Metformin", "generic": "Metformin", "category": "Diabetes"},
        {"name": "Glucophage", "generic": "Metformin", "category": "Diabetes"},
        {"name": "Atorvastatin", "generic": "Atorvastatin", "category": "Cholesterol (Statin)"},
        {"name": "Lipitor", "generic": "Atorvastatin", "category": "Cholesterol (Statin)"},
        {"name": "Simvastatin", "generic": "Simvastatin", "category": "Cholesterol (Statin)"},
        {"name": "Zocor", "generic": "Simvastatin", "category": "Cholesterol (Statin)"},
        {"name": "Rosuvastatin", "generic": "Rosuvastatin", "category": "Cholesterol (Statin)"},
        {"name": "Crestor", "generic": "Rosuvastatin", "category": "Cholesterol (Statin)"},
        {"name": "Omeprazole", "generic": "Omeprazole", "category": "Acid Reflux (PPI)"},
        {"name": "Prilosec", "generic": "Omeprazole", "category": "Acid Reflux (PPI)"},
        {"name": "Esomeprazole", "generic": "Esomeprazole", "category": "Acid Reflux (PPI)"},
        {"name": "Nexium", "generic": "Esomeprazole", "category": "Acid Reflux (PPI)"},
        {"name": "Amlodipine", "generic": "Amlodipine", "category": "Blood Pressure (Calcium Blocker)"},
        {"name": "Norvasc", "generic": "Amlodipine", "category": "Blood Pressure (Calcium Blocker)"},
        {"name": "Metoprolol", "generic": "Metoprolol", "category": "Blood Pressure/Heart (Beta Blocker)"},
        {"name": "Lopressor", "generic": "Metoprolol", "category": "Blood Pressure/Heart (Beta Blocker)"},
        {"name": "Losartan", "generic": "Losartan", "category": "Blood Pressure (ARB)"},
        {"name": "Cozaar", "generic": "Losartan", "category": "Blood Pressure (ARB)"},
        {"name": "Hydrochlorothiazide", "generic": "Hydrochlorothiazide", "category": "Diuretic"},
        {"name": "HCTZ", "generic": "Hydrochlorothiazide", "category": "Diuretic"},
        {"name": "Furosemide", "generic": "Furosemide", "category": "Diuretic"},
        {"name": "Lasix", "generic": "Furosemide", "category": "Diuretic"},
        {"name": "Clopidogrel", "generic": "Clopidogrel", "category": "Blood Thinner"},
        {"name": "Plavix", "generic": "Clopidogrel", "category": "Blood Thinner"},
        {"name": "Levothyroxine", "generic": "Levothyroxine", "category": "Thyroid"},
        {"name": "Synthroid", "generic": "Levothyroxine", "category": "Thyroid"},
        {"name": "Gabapentin", "generic": "Gabapentin", "category": "Nerve Pain/Seizures"},
        {"name": "Neurontin", "generic": "Gabapentin", "category": "Nerve Pain/Seizures"},
        {"name": "Alprazolam", "generic": "Alprazolam", "category": "Anxiety"},
        {"name": "Xanax", "generic": "Alprazolam", "category": "Anxiety"},
        {"name": "Diazepam", "generic": "Diazepam", "category": "Anxiety/Muscle Relaxant"},
        {"name": "Valium", "generic": "Diazepam", "category": "Anxiety/Muscle Relaxant"},
        {"name": "Zolpidem", "generic": "Zolpidem", "category": "Sleep Aid"},
        {"name": "Ambien", "generic": "Zolpidem", "category": "Sleep Aid"},
        {"name": "Fluoxetine", "generic": "Fluoxetine", "category": "Antidepressant (SSRI)"},
        {"name": "Prozac", "generic": "Fluoxetine", "category": "Antidepressant (SSRI)"},
        {"name": "Sertraline", "generic": "Sertraline", "category": "Antidepressant (SSRI)"},
        {"name": "Zoloft", "generic": "Sertraline", "category": "Antidepressant (SSRI)"},
        {"name": "Escitalopram", "generic": "Escitalopram", "category": "Antidepressant (SSRI)"},
        {"name": "Lexapro", "generic": "Escitalopram", "category": "Antidepressant (SSRI)"},
        {"name": "Prednisone", "generic": "Prednisone", "category": "Steroid"},
        {"name": "Albuterol", "generic": "Albuterol", "category": "Asthma/COPD"},
        {"name": "Ventolin", "generic": "Albuterol", "category": "Asthma/COPD"},
        {"name": "Montelukast", "generic": "Montelukast", "category": "Asthma/Allergies"},
        {"name": "Singulair", "generic": "Montelukast", "category": "Asthma/Allergies"},
        {"name": "Cetirizine", "generic": "Cetirizine", "category": "Allergy"},
        {"name": "Zyrtec", "generic": "Cetirizine", "category": "Allergy"},
        {"name": "Loratadine", "generic": "Loratadine", "category": "Allergy"},
        {"name": "Claritin", "generic": "Loratadine", "category": "Allergy"},
        {"name": "Diphenhydramine", "generic": "Diphenhydramine", "category": "Allergy/Sleep"},
        {"name": "Benadryl", "generic": "Diphenhydramine", "category": "Allergy/Sleep"},
    ]
    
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
    try:
        result = await db.execute(
            select(InteractionCheck)
            .order_by(InteractionCheck.created_at.desc())
            .limit(limit)
        )
        checks = result.scalars().all()
    except Exception as e:
        logger.error(f"Failed to fetch history: {e}")
        raise HTTPException(status_code=500, detail="Failed to retrieve check history")
    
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
    try:
        # Total checks
        total_result = await db.execute(select(func.count(InteractionCheck.id)))
        total_checks = total_result.scalar() or 0
        
        # Interactions found
        found_result = await db.execute(
            select(func.count(InteractionCheck.id))
            .where(InteractionCheck.interaction_found.is_(True))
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
    except Exception as e:
        logger.error(f"Failed to fetch statistics: {e}")
        raise HTTPException(status_code=500, detail="Failed to retrieve statistics")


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
