from typing import List
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

# Reuse core infrastructure and user dependency
from database import get_db
from models import Usuario
from security import get_current_user


from app.domains.career.models import ResumeAnalysis, MockInterview
from app.domains.career.schemas import (
    ResumeAnalyzeRequest,
    ResumeAnalysisResponse,
    MockInterviewSubmitRequest,
    MockInterviewResponse,
    CareerHistorySummary,
)
from app.domains.career.service import analyze_resume_with_ai, evaluate_interview_with_ai

router = APIRouter(prefix="/api/v2/career", tags=["Career Domain v2"])


@router.post("/analyze", response_model=ResumeAnalysisResponse)
async def analyze_resume(
    req: ResumeAnalyzeRequest,
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    """
    Analyze resume against target JD using LLM, persist result in MySQL,
    and return structured diagnostic report + 5 tailored interview questions.
    """
    try:
        ai_result = await analyze_resume_with_ai(
            job_title=req.job_title,
            jd_text=req.jd_text,
            resume_text=req.resume_text,
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"AI Resume Analysis failed: {str(e)}")

    # Save diagnostic record to database
    record = ResumeAnalysis(
        user_id=current_user.id_usuario,
        job_title=req.job_title,
        jd_text=req.jd_text,
        resume_text=req.resume_text,
        match_score=ai_result.match_score,
        analysis_data=ai_result.model_dump(),
    )
    db.add(record)
    db.commit()
    db.refresh(record)

    return ResumeAnalysisResponse(
        id=record.id,
        job_title=record.job_title,
        created_at=record.created_at,
        result=ai_result,
    )


@router.post("/interview/evaluate", response_model=MockInterviewResponse)
async def evaluate_mock_interview(
    req: MockInterviewSubmitRequest,
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    """
    Evaluate user's answers to the 5 tailored interview questions,
    generate 5-axis radar chart scores, and store history for progress tracking.
    """
    analysis = (
        db.query(ResumeAnalysis)
        .filter(
            ResumeAnalysis.id == req.analysis_id,
            ResumeAnalysis.user_id == current_user.id_usuario,
        )
        .first()
    )
    if not analysis:
        raise HTTPException(status_code=404, detail="Resume analysis record not found")

    try:
        answers_payload = [item.model_dump() for item in req.answers]
        eval_result = await evaluate_interview_with_ai(
            job_title=analysis.job_title,
            answers=answers_payload,
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"AI Interview Evaluation failed: {str(e)}")

    # Save mock interview result to database
    interview_record = MockInterview(
        user_id=current_user.id_usuario,
        analysis_id=analysis.id,
        overall_score=eval_result.overall_score,
        radar_dimensions=eval_result.radar_dimensions,
        evaluations=[ev.model_dump() for ev in eval_result.evaluations],
    )
    db.add(interview_record)
    db.commit()
    db.refresh(interview_record)

    return MockInterviewResponse(
        id=interview_record.id,
        analysis_id=interview_record.analysis_id,
        overall_score=interview_record.overall_score,
        created_at=interview_record.created_at,
        result=eval_result,
    )


@router.get("/history", response_model=CareerHistorySummary)
def get_career_history(
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    """
    Fetch historical resume analyses and mock interview records
    for frontend trend charts and radar visualization.
    """
    analyses = (
        db.query(ResumeAnalysis)
        .filter(ResumeAnalysis.user_id == current_user.id_usuario)
        .order_by(ResumeAnalysis.created_at.desc())
        .all()
    )

    interviews = (
        db.query(MockInterview)
        .filter(MockInterview.user_id == current_user.id_usuario)
        .order_by(MockInterview.created_at.asc())  # Ascending order for timeline chart
        .all()
    )

    formatted_analyses = [
        ResumeAnalysisResponse(
            id=a.id,
            job_title=a.job_title,
            created_at=a.created_at,
            result=a.analysis_data,
        )
        for a in analyses
    ]

    formatted_interviews = [
        MockInterviewResponse(
            id=i.id,
            analysis_id=i.analysis_id,
            overall_score=i.overall_score,
            created_at=i.created_at,
            result={
                "overall_score": i.overall_score,
                "radar_dimensions": i.radar_dimensions,
                "evaluations": i.evaluations,
            },
        )
        for i in interviews
    ]

    return CareerHistorySummary(
        analyses=formatted_analyses,
        interviews=formatted_interviews,
    )
