"""
Configuration management for backend
"""
import os
from typing import Optional, List
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    # Server
    host: str = "0.0.0.0"
    port: int = 8000
    reload: bool = False
    
    # Model
    model_path: str = "yolo12x.pt"
    model_device: Optional[str] = None  # auto-detect if None
    confidence_threshold: float = 0.25
    batch_size: int = 1
    
    # WebSocket
    max_connections: int = 10
    rate_limit_per_minute: int = 60
    
    # Security
    allowed_origins: List[str] = ["http://localhost:3000", "http://localhost:8000"]
    max_file_size_mb: int = 100
    
    # Logging
    log_level: str = "INFO"
    log_file: Optional[str] = "logs/app.log"
    
    class Config:
        env_file = ".env"
        case_sensitive = False

settings = Settings()