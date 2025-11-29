"""
Backend FastAPI + WebSocket + YOLO
Production-ready with error handling, logging, rate limiting
"""

import cv2
import numpy as np
import torch
from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
import time
import uuid

from backend.config import settings
from backend.utils.logger import logger
from backend.utils.rate_limiter import rate_limiter
from backend.utils.model_manager import model_manager

# Initialize FastAPI app
app = FastAPI(
    title="YOLO Video Detection API",
    description="Production-ready real-time video object detection",
    version="1.0.0"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Connection manager
class ConnectionManager:
    def __init__(self):
        self.active_connections: dict = {}
    
    async def connect(self, websocket: WebSocket, client_id: str):
        await websocket.accept()
        self.active_connections[client_id] = websocket
        logger.info(f"Client connected: {client_id}")
    
    def disconnect(self, client_id: str):
        if client_id in self.active_connections:
            del self.active_connections[client_id]
            rate_limiter.reset(client_id)
            logger.info(f"Client disconnected: {client_id}")
    
    async def send_bytes(self, client_id: str, data: bytes):
        if client_id in self.active_connections:
            await self.active_connections[client_id].send_bytes(data)

manager = ConnectionManager()

def process_frame(jpeg_bytes: bytes) -> bytes:
    """
    Decode JPEG → YOLO detect → Draw boxes → Encode JPEG
    With error handling and validation
    """
    try:
        # Validate input
        if not jpeg_bytes or len(jpeg_bytes) == 0:
            raise ValueError("Empty frame data")
        
        if len(jpeg_bytes) > settings.max_file_size_mb * 1024 * 1024:
            raise ValueError(f"Frame too large: {len(jpeg_bytes)} bytes")
        
        # Decode JPEG
        nparr = np.frombuffer(jpeg_bytes, np.uint8)
        frame = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
        
        if frame is None:
            logger.warning("Failed to decode JPEG frame")
            return jpeg_bytes
        
        # Run YOLO inference
        results = model_manager.predict(
            frame,
            classes=[0],  # person only
            conf=settings.confidence_threshold,
            verbose=False
        )
        
        # Draw bounding boxes
        for result in results:
            boxes = result.boxes
            if boxes is not None:
                for box in boxes:
                    x1, y1, x2, y2 = box.xyxy[0].cpu().numpy().astype(int)
                    conf = float(box.conf[0].cpu().numpy())
                    
                    # Draw rectangle
                    cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 255, 0), 2)
                    
                    # Draw label
                    label = f"person {conf:.2f}"
                    label_size, _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.5, 2)
                    cv2.rectangle(frame, (x1, y1 - label_size[1] - 10), 
                                (x1 + label_size[0], y1), (0, 255, 0), -1)
                    cv2.putText(frame, label, (x1, y1 - 5), 
                              cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 0), 2)
        
        # Encode back to JPEG
        _, encoded = cv2.imencode('.jpg', frame, [cv2.IMWRITE_JPEG_QUALITY, 85])
        return encoded.tobytes()
        
    except Exception as e:
        logger.error(f"Frame processing error: {e}")
        raise

@app.websocket("/ws/detect_video")
async def websocket_detect_video(websocket: WebSocket):
    """
    WebSocket endpoint with rate limiting and error handling
    """
    client_id = str(uuid.uuid4())
    
    try:
        await manager.connect(websocket, client_id)
        
        while True:
            # Rate limiting check
            if not rate_limiter.is_allowed(client_id):
                await websocket.send_json({
                    "error": "Rate limit exceeded",
                    "message": "Too many requests. Please slow down."
                })
                await websocket.close(code=1008)
                break
            
            # Receive frame
            try:
                data = await websocket.receive_bytes()
            except Exception as e:
                logger.error(f"Error receiving data: {e}")
                break
            
            # Process frame
            start_time = time.time()
            try:
                processed_frame = process_frame(data)
                processing_time = (time.time() - start_time) * 1000
                logger.debug(f"Frame processed in {processing_time:.2f}ms")
                
                await manager.send_bytes(client_id, processed_frame)
            except Exception as e:
                logger.error(f"Processing error: {e}")
                await websocket.send_json({
                    "error": "Processing failed",
                    "message": str(e)
                })
                
    except WebSocketDisconnect:
        logger.info(f"WebSocket disconnected: {client_id}")
    except Exception as e:
        logger.error(f"WebSocket error: {e}")
    finally:
        manager.disconnect(client_id)

@app.get("/")
async def root():
    """Health check endpoint"""
    return {
        "status": "running",
        "model": settings.model_path,
        "device": model_manager.get_device(),
        "version": "1.0.0"
    }

@app.get("/health")
async def health():
    """Detailed health check"""
    return {
        "status": "ok",
        "gpu": torch.cuda.is_available(),
        "device": model_manager.get_device(),
        "active_connections": len(manager.active_connections),
        "model_loaded": model_manager.model is not None
    }

@app.exception_handler(Exception)
async def global_exception_handler(request, exc):
    """Global exception handler"""
    logger.error(f"Unhandled exception: {exc}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content={"error": "Internal server error", "message": str(exc)}
    )

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        app,
        host=settings.host,
        port=settings.port,
        reload=settings.reload,
        log_config=None  # Use our custom logger
    )