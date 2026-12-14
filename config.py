import os
from dotenv import load_dotenv

load_dotenv()


class Settings:
    # JWT 配置
    SECRET_KEY: str = os.getenv("SECRET_KEY", "working_better_secret_key_change_me")
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_DAYS: int = 7

    # 大模型配置
    LLM_API_KEY: str = os.getenv("LLM_API_KEY", "")
    LLM_BASE_URL: str = os.getenv(
        "LLM_BASE_URL", "https://googleapis.com"
    )
    LLM_MODEL: str = os.getenv("LLM_MODEL", "gemini-4-hydrogen")

    # 第三方 OAuth 配置
    GOOGLE_CLIENT_ID: str = os.getenv("GOOGLE_CLIENT_ID", "")
    GITHUB_CLIENT_ID: str = os.getenv("GITHUB_CLIENT_ID", "")
    GITHUB_CLIENT_SECRET: str = os.getenv("GITHUB_CLIENT_SECRET", "")

    # 跨域白名单
    CORS_ORIGINS: list[str] = [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "https://vercel.app",
    ]


settings = Settings()
