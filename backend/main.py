"""
Backend FastAPI + WebSocket + YOLO
Real-time video object detection (person only)
"""

import io
import cv2
import numpy as np
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from ultralytics import YOLO
import torch

# Initialize FastAPI app
app = FastAPI(title="YOLO Video Detection API")

# CORS middleware for frontend connection
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Load YOLO model once at startup
print("Loading YOLO model...")
model = YOLO("yolo12x.pt")

# Move model to GPU if available
device = "cuda" if torch.cuda.is_available() else "cpu"
model.to(device)
print(f"Model loaded on: {device}")


def process_frame(jpeg_bytes: bytes) -> bytes:
    """
    Decode JPEG → YOLO detect (class 0 = person) → Draw boxes → Encode JPEG
    """
    # Decode JPEG to numpy array
    nparr = np.frombuffer(jpeg_bytes, np.uint8)
    frame = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
    
    if frame is None:
        return jpeg_bytes
    
    # Run YOLO inference (only class 0 = person)
    results = model(frame, classes=[0], verbose=False)
    
    # Draw bounding boxes
    for result in results:
        boxes = result.boxes
        if boxes is not None:
            for box in boxes:
                # Get box coordinates
                x1, y1, x2, y2 = box.xyxy[0].cpu().numpy().astype(int)
                conf = float(box.conf[0].cpu().numpy())
                
                # Draw rectangle (green color)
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


@app.websocket("/ws/detect_video")
async def websocket_detect_video(websocket: WebSocket):
    """
    WebSocket endpoint for real-time video detection.
    Receives JPEG frames, returns JPEG frames with detection boxes.
    """
    await websocket.accept()
    print("Client connected")
    
    try:
        while True:
            # Receive JPEG frame as bytes
            data = await websocket.receive_bytes()
            
            # Process frame with YOLO
            processed_frame = process_frame(data)
            
            # Send back processed JPEG
            await websocket.send_bytes(processed_frame)
            
    except WebSocketDisconnect:
        print("Client disconnected")
    except Exception as e:
        print(f"Error: {e}")
        await websocket.close()


@app.get("/")
async def root():
    """Health check endpoint"""
    return {
        "status": "running",
        "model": "yolov12n",
        "device": device
    }


@app.get("/health")
async def health():
    """Health check"""
    return {"status": "ok", "gpu": torch.cuda.is_available()}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)

