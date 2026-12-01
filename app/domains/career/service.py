import os
import json
import asyncio
from typing import List, Dict
from openai import AsyncOpenAI, APIStatusError
from app.domains.career.schemas import ResumeAnalysisAIResult, MockInterviewAIResult


def _get_llm_client() -> tuple[AsyncOpenAI, str]:
    api_key = os.getenv("LLM_API_KEY")
    host = "https://googleapis.com"
    path = "/v1beta/openai/"
    base_url = os.getenv("LLM_BASE_URL", host + path)
    model_name = os.getenv("LLM_MODEL", "gemini-4-hydrogen")

    if not api_key:
        raise ValueError("Missing LLM_API_KEY in environment variables")

    return AsyncOpenAI(api_key=api_key, base_url=base_url), model_name


async def _call_llm_with_fallback(
    messages: list, temperature: float = 0.3
) -> str:
    """
    Call primary LLM with automatic retry and fallback model on 503 overload errors.
    """
    client, primary_model = _get_llm_client()
    fallback_model = os.getenv("LLM_FALLBACK_MODEL", "gemini-3.5-flash-lite")
    models_to_try = [primary_model, fallback_model]

    last_error = None
    for model in models_to_try:
        for attempt in range(2):
            try:
                response = await client.chat.completions.create(
                    model=model,
                    messages=messages,
                    response_format={"type": "json_object"},
                    temperature=temperature,
                )
                return response.choices[0].message.content
            except APIStatusError as e:
                last_error = e
                # Retry if server is temporarily overloaded (503) or rate-limited (429)
                if e.status_code in (503, 429):
                    await asyncio.sleep(1.5)
                    continue
                raise e
            except Exception as e:
                last_error = e
                raise e

    raise last_error


async def analyze_resume_with_ai(
    job_title: str, jd_text: str, resume_text: str
) -> ResumeAnalysisAIResult:
    system_prompt = """
    You are an expert Technical Recruiter and Senior Engineering Manager.
    Analyze the candidate's resume against the target Job Description (JD).
    Respond in the same language as the Job Description (e.g., Spanish or English).
    Return STRICTLY a valid JSON object matching this exact schema:
    {
      "match_score": 85,
      "missing_keywords": ["keyword1", "keyword2"],
      "strengths": ["strength1", "strength2"],
      "rewrite_suggestions": [
        {
          "section": "Experience / Projects",
          "original_text": "Original bullet from resume",
          "improved_text": "Rewritten bullet using STAR method and metrics",
          "reason": "Why this improvement increases interview chances"
        }
      ],
      "tailored_questions": [
        "Technical question 1",
        "Technical question 2",
        "Technical question 3",
        "Technical question 4",
        "Technical question 5"
      ]
    }
    """

    user_prompt = f"""
    Target Job Title: {job_title}
    
    --- JOB DESCRIPTION ---
    {jd_text}
    
    --- CANDIDATE RESUME ---
    {resume_text}
    """

    raw_content = await _call_llm_with_fallback(
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        temperature=0.3,
    )
    return ResumeAnalysisAIResult(**json.loads(raw_content))


async def evaluate_interview_with_ai(
    job_title: str, answers: List[Dict[str, str]]
) -> MockInterviewAIResult:
    system_prompt = """
    You are a Senior Technical Interviewer evaluating a candidate for a software developer role.
    Grade each answer objectively from 0 to 100, provide constructive feedback, and give a strong reference answer.
    Respond in the same language as the questions/answers.
    Return STRICTLY a valid JSON object matching this exact schema:
    {
      "overall_score": 82,
      "radar_dimensions": {
        "Backend & APIs": 85,
        "Databases & ORM": 80,
        "Frontend & UI": 78,
        "Architecture & Security": 84,
        "Communication Clarity": 85
      },
      "evaluations": [
        {
          "question": "Question text",
          "user_answer": "Candidate's answer",
          "score": 80,
          "feedback": "Specific strengths and missing technical points",
          "reference_answer": "Ideal concise senior-level response"
        }
      ]
    }
    """

    raw_content = await _call_llm_with_fallback(
        messages=[
            {"role": "system", "content": system_prompt},
            {
                "role": "user",
                "content": f"Target Role: {job_title}\nCandidate Q&A JSON:\n{json.dumps(answers, ensure_ascii=False)}",
            },
        ],
        temperature=0.3,
    )
    return MockInterviewAIResult(**json.loads(raw_content))
