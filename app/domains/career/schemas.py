from datetime import datetime
from typing import List, Dict
from pydantic import BaseModel, Field


# ================= 1. Resume & JD Analysis Schemas =================

class ResumeAnalyzeRequest(BaseModel):
    job_title: str = Field(..., min_length=2, description="Target job title")
    jd_text: str = Field(..., min_length=10, description="Job description text")
    resume_text: str = Field(..., min_length=20, description="Candidate resume text")


class RewriteSuggestion(BaseModel):
    section: str
    original_text: str
    improved_text: str
    reason: str


class ResumeAnalysisAIResult(BaseModel):
    match_score: int = Field(..., ge=0, le=100)
    missing_keywords: List[str]
    strengths: List[str]
    rewrite_suggestions: List[RewriteSuggestion]
    tailored_questions: List[str] = Field(..., min_length=5, max_length=5)


class ResumeAnalysisResponse(BaseModel):
    id: int
    job_title: str
    created_at: datetime
    result: ResumeAnalysisAIResult


# ================= 2. AI Mock Interview & Radar Schemas =================

class AnswerItem(BaseModel):
    question: str
    user_answer: str


class MockInterviewSubmitRequest(BaseModel):
    analysis_id: int
    answers: List[AnswerItem]


class QuestionEvaluation(BaseModel):
    question: str
    user_answer: str
    score: int = Field(..., ge=0, le=100)
    feedback: str
    reference_answer: str


class MockInterviewAIResult(BaseModel):
    overall_score: int = Field(..., ge=0, le=100)
    radar_dimensions: Dict[str, int]
    evaluations: List[QuestionEvaluation]


class MockInterviewResponse(BaseModel):
    id: int
    analysis_id: int
    overall_score: int
    created_at: datetime
    result: MockInterviewAIResult


# ================= 3. Historical Progress Summary =================

class CareerHistorySummary(BaseModel):
    analyses: List[ResumeAnalysisResponse]
    interviews: List[MockInterviewResponse]
