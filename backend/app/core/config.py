from pydantic_settings import BaseSettings
from pydantic import field_validator
from typing import Optional
import logging

logger = logging.getLogger(__name__)


class Settings(BaseSettings):
    """
    Application settings loaded from environment variables
    """
    # Application
    APP_NAME: str = "Healthcare AI System"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = True

    # Database
    DATABASE_URL: str = "postgresql://postgres:pwd@localhost:5432/healthcare_ai"

    @field_validator("DATABASE_URL", mode="before")
    @classmethod
    def assemble_db_connection(cls, v: Optional[str]) -> str:
        if not v or not isinstance(v, str) or len(v.strip()) == 0:
            logger.warning("DATABASE_URL is empty or missing. Falling back to local SQLite.")
            return "sqlite:///./healthcare_ai.db"
        
        # SQLAlchemy 2.0+ requires 'postgresql://' instead of 'postgres://'
        if v.startswith("postgres://"):
            logger.info("Normalizing DATABASE_URL scheme from postgres:// to postgresql://")
            return v.replace("postgres://", "postgresql://", 1)
        
        return v
    
    # Groq API
    GROQ_API_KEY: str = "your key"
    GROQ_MODEL: str = "llama-3.1-8b-instant"
    
    # File Upload
    UPLOAD_DIR: str = "uploads"
    MAX_FILE_SIZE: int = 10 * 1024 * 1024  # 10MB
    ALLOWED_EXTENSIONS: set = {".pdf", ".jpg", ".jpeg", ".png"}
    
    # CORS
    CORS_ORIGINS: list = ["http://localhost:3000", "http://localhost:5173"]
    
    # Server
    HOST: str = "0.0.0.0"
    PORT: int = 8000
    
    class Config:
        env_file = ".env"
        case_sensitive = True


# Create settings instance
settings = Settings()
