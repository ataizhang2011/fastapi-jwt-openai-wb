from fastapi import APIRouter, Depends, HTTPException
from models import Usuario
from schemas import AIBreakdownRequest, AIBreakdownResponse
from security import get_current_user
from services import ai_service

router = APIRouter(prefix="/api/ai", tags=["AI Assistant"])


@router.post("/breakdown", response_model=AIBreakdownResponse)
async def ai_breakdown_task(
    req: AIBreakdownRequest,
    current_user: Usuario = Depends(get_current_user),
):
    try:
        return await ai_service.breakdown_requirement(req.requirement)
    except RuntimeError as e:
        raise HTTPException(status_code=500, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error IA: {str(e)}")
