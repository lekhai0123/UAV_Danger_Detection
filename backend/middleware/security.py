"""
Security middleware
"""
import os
from fastapi import Request, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from backend.utils.logger import logger

security = HTTPBearer()

def validate_file_upload(file_content: bytes, max_size_mb: int = 100) -> bool:
    """Validate uploaded file"""
    max_size = max_size_mb * 1024 * 1024
    if len(file_content) > max_size:
        raise HTTPException(
            status_code=413,
            detail=f"File too large. Maximum size: {max_size_mb}MB"
        )
    return True

def sanitize_input(input_str: str) -> str:
    """Sanitize user input"""
    # Remove potentially dangerous characters
    dangerous_chars = ['<', '>', '&', '"', "'", '/', '\\']
    for char in dangerous_chars:
        input_str = input_str.replace(char, '')
    return input_str.strip()