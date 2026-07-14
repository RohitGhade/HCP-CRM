import os
from dotenv import load_dotenv
from pydantic_settings import BaseSettings

load_dotenv()

class Settings(BaseSettings):
    groq_api_key: str = os.getenv("GROQ_API_KEY", "GROQ_API_KEY_NOT_SET")
    groq_fast_model: str = os.getenv("GROQ_FAST_MODEL", "openai/gpt-oss-20b")
    groq_reasoning_model: str = os.getenv("GROQ_REASONING_MODEL", "openai/gpt-oss-120b")
    database_url: str = os.getenv("DATABASE_URL", "sqlite:///./hcp_crm.db")
    frontend_origin: str = os.getenv("FRONTEND_ORIGIN", "http://localhost:5173")


settings = Settings()
print(f"DEBUG: Using fast model = {settings.groq_fast_model}")