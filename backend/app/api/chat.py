from fastapi import APIRouter, HTTPException, Depends
from sqlalchemy.orm import Session
from ..core.database import get_db
from ..services.llm_service import LLMService
from ..schemas.chat import ChatRequest, ChatResponse
from ..models.visit import Visit
from ..models.summary import Summary
from ..models.patient import Patient

router = APIRouter(prefix="/chat", tags=["Chat"])
llm_service = LLMService()

@router.post("/", response_model=ChatResponse)
def chat_with_patient_context(request: ChatRequest, db: Session = Depends(get_db)):
    """
    Chat with the patient's medical history context.
    The context is derived from the patient associated with the provided visit_id.
    """
    # 1. Get the current visit to find the patient
    visit = db.query(Visit).filter(Visit.visit_id == request.visit_id).first()
    if not visit:
        raise HTTPException(status_code=404, detail="Visit not found")

    # 2. Get the patient
    patient = visit.patient
    if not patient:
        raise HTTPException(status_code=404, detail="Patient not found")
    
    # 3. Get ALL visits for this patient to build a timeline
    all_visits = db.query(Visit).filter(Visit.patient_id == patient.patient_id).order_by(Visit.visit_date).all()
    
    context_parts = []
    context_parts.append(f"Patient Name: {patient.name}")
    context_parts.append(f"Patient Age: {patient.age}, Gender: {patient.gender}")
    if patient.medical_history:
        context_parts.append(f"Medical History: {patient.medical_history}")
    
    context_parts.append("\n=== VISIT HISTORY ===")
    
    for v in all_visits:
        date_str = v.visit_date.strftime("%Y-%m-%d") if v.visit_date else "Unknown Date"
        summary = db.query(Summary).filter(Summary.visit_id == v.visit_id).first()
        
        # Only include visits with summaries or relevant data
        if summary:
            context_parts.append(f"\n[Visit Date: {date_str}]")
            context_parts.append(f"Summary: {summary.summary_text}")
            if summary.key_findings:
                 context_parts.append(f"Key Findings: {summary.key_findings}")
    
    full_context = "\n".join(context_parts)
    
    # 4. Call LLM
    answer = llm_service.answer_patient_question(full_context, request.question)
    
    return ChatResponse(answer=answer)