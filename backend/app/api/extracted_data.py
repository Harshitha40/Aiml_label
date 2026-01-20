"""
API endpoint for getting formatted extracted data
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..core.database import get_db
from ..services.database_service import DatabaseService
from ..utils.data_formatter import format_extracted_data_as_string, format_extracted_data_as_html

router = APIRouter(prefix="/extracted-data", tags=["Extracted Data"])


@router.get("/{visit_id}/formatted")
async def get_formatted_extracted_data(
    visit_id: str,
    format: str = "text",  # "text" or "html"
    db: Session = Depends(get_db)
):
    """
    Get extracted data in formatted string format
    
    Args:
        visit_id: Visit ID
        format: Output format - "text" for plain text, "html" for HTML
        
    Returns:
        Formatted extracted data as string
    """
    try:
        # Get visit
        visit = DatabaseService.get_visit(db, visit_id)
        if not visit:
            raise HTTPException(status_code=404, detail="Visit not found")
        
        # Get cleaned text which contains extracted data
        cleaned_text = DatabaseService.get_cleaned_text_by_visit(db, visit_id)
        if not cleaned_text:
            raise HTTPException(
                status_code=404,
                detail="No cleaned text found. Please run cleaning first."
            )
        
        # Format the extracted data
        if format.lower() == "html":
            formatted_data = format_extracted_data_as_html(cleaned_text.extracted_data)
        else:
            formatted_data = format_extracted_data_as_string(cleaned_text.extracted_data)
        
        return {
            "visit_id": visit_id,
            "format": format,
            "formatted_data": formatted_data,
            "raw_data": cleaned_text.extracted_data
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error formatting extracted data: {str(e)}"
        )


@router.get("/{visit_id}/raw")
async def get_raw_extracted_data(
    visit_id: str,
    db: Session = Depends(get_db)
):
    """
    Get raw extracted data (JSON format)
    
    Args:
        visit_id: Visit ID
        
    Returns:
        Raw extracted data
    """
    try:
        # Get visit
        visit = DatabaseService.get_visit(db, visit_id)
        if not visit:
            raise HTTPException(status_code=404, detail="Visit not found")
        
        # Get cleaned text which contains extracted data
        cleaned_text = DatabaseService.get_cleaned_text_by_visit(db, visit_id)
        if not cleaned_text:
            raise HTTPException(
                status_code=404,
                detail="No cleaned text found. Please run cleaning first."
            )
        
        return {
            "visit_id": visit_id,
            "extracted_data": cleaned_text.extracted_data
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error retrieving extracted data: {str(e)}"
        )
