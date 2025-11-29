"""
Rate limiting for WebSocket connections
"""
import time
from collections import defaultdict
from typing import Dict
from backend.utils.logger import logger

class RateLimiter:
    """Simple rate limiter for WebSocket connections"""
    
    def __init__(self, max_requests: int = 60, window_seconds: int = 60):
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self.requests: Dict[str, list] = defaultdict(list)
    
    def is_allowed(self, client_id: str) -> bool:
        """Check if request is allowed"""
        now = time.time()
        client_requests = self.requests[client_id]
        
        # Remove old requests outside window
        client_requests[:] = [req_time for req_time in client_requests 
                             if now - req_time < self.window_seconds]
        
        if len(client_requests) >= self.max_requests:
            logger.warning(f"Rate limit exceeded for client {client_id}")
            return False
        
        client_requests.append(now)
        return True
    
    def reset(self, client_id: str):
        """Reset rate limit for client"""
        if client_id in self.requests:
            del self.requests[client_id]

rate_limiter = RateLimiter()