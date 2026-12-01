from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey, JSON, func
from database import Base


class ResumeAnalysis(Base):
    __tablename__ = "resume_analyses"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("usuarios.id_usuario"), nullable=False, index=True)
    job_title = Column(String(150), nullable=False)
    jd_text = Column(Text, nullable=False)
    resume_text = Column(Text, nullable=False)
    match_score = Column(Integer, nullable=False)
    analysis_data = Column(JSON, nullable=False)
    created_at = Column(DateTime, server_default=func.now())


class MockInterview(Base):
    __tablename__ = "mock_interviews"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("usuarios.id_usuario"), nullable=False, index=True)
    analysis_id = Column(Integer, ForeignKey("resume_analyses.id"), nullable=False)
    overall_score = Column(Integer, nullable=False)
    radar_dimensions = Column(JSON, nullable=False)
    evaluations = Column(JSON, nullable=False)
    created_at = Column(DateTime, server_default=func.now())
