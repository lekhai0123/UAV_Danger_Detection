"""
Backend FastAPI + WebSocket + YOLO + Gemini LLM
Real-time video object detection (person only) + AI danger analysis
"""

import io
import json
import re
import base64
import cv2
import numpy as np
from fastapi import FastAPI, WebSocket, WebSocketDisconnect, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from ultralytics import YOLO
import torch
from google import genai
from PIL import Image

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

# Initialize Gemini API
GEMINI_API_KEY = "your_api_key"
gemini_client = genai.Client(api_key=GEMINI_API_KEY)
print("Gemini API initialized")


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


@app.post("/api/analyze_danger")
async def analyze_danger(file: UploadFile = File(...)):
    """
    Analyze video frame/image for danger detection using Gemini LLM.
    Returns: number of people in danger and video description.
    """
    try:
        # Read image data
        image_data = await file.read()
        
        # Convert bytes to PIL Image
        nparr = np.frombuffer(image_data, np.uint8)
        frame = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
        
        if frame is None:
            raise HTTPException(status_code=400, detail="Invalid image data")
        
        # Convert BGR to RGB for PIL
        frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        pil_image = Image.fromarray(frame_rgb)
        
        # Prepare prompt for Gemini
        prompt = """
        Phân tích hình ảnh này từ video UAV (drone) và trả lời bằng tiếng Việt:
        
        1. Đếm số lượng người đang gặp nguy hiểm trong hình ảnh. Nguy hiểm có thể bao gồm:
           - Người đang ở gần vùng nguy hiểm (lửa, nước, vách đá, v.v.)
           - Người đang trong tình huống khẩn cấp
           - Người cần được cứu hộ
           - Người đang gặp tai nạn
        
        2. Mô tả chi tiết về video/hình ảnh này, bao gồm:
           - Cảnh quan và môi trường
           - Số lượng người có trong hình
           - Tình huống hiện tại
           - Mức độ nguy hiểm
           - Bất kỳ chi tiết quan trọng nào khác
        
        Trả lời theo định dạng JSON:
        {
            "so_nguoi_nguy_hiem": <số>,
            "mo_ta": "<mô tả chi tiết>",
            "muc_do_nguy_hiem": "<thấp/trung bình/cao>",
            "chi_tiet": "<các chi tiết bổ sung>"
        }
        """
        
        # Call Gemini API with image
        # Convert PIL image to bytes for API
        img_bytes = io.BytesIO()
        pil_image.save(img_bytes, format='JPEG')
        img_bytes.seek(0)
        img_data = img_bytes.read()
        img_base64 = base64.b64encode(img_data).decode('utf-8')
        
        # Prepare contents for Gemini API
        # Simple format: list of parts
        contents = [
            {"text": prompt},
            {
                "inline_data": {
                    "mime_type": "image/jpeg",
                    "data": img_base64
                }
            }
        ]
        
        # Call Gemini API
        # Try different model names in order
        response = None
        model_names = ["gemini-1.5-flash", "gemini-1.5-pro", "gemini-pro"]
        last_error = None
        
        for model_name in model_names:
            try:
                response = gemini_client.models.generate_content(
                    model=model_name,
                    contents=contents
                )
                print(f"Successfully called Gemini API with {model_name}")
                break
            except Exception as e:
                last_error = e
                print(f"Failed with {model_name}: {str(e)}")
                continue
        
        if response is None:
            error_msg = f"Failed to call Gemini API with all model names. Last error: {str(last_error)}"
            print(error_msg)
            raise Exception(error_msg)
        
        # Extract response text
        response_text = response.text
        
        # Extract JSON from response (in case there's extra text)
        json_match = re.search(r'\{.*\}', response_text, re.DOTALL)
        if json_match:
            result = json.loads(json_match.group())
        else:
            # If no JSON found, return raw response
            result = {
                "so_nguoi_nguy_hiem": 0,
                "mo_ta": response_text,
                "muc_do_nguy_hiem": "không xác định",
                "chi_tiet": response_text
            }
        
        return JSONResponse(content={
            "success": True,
            "data": result,
            "raw_response": response_text
        })
        
    except Exception as e:
        print(f"Error analyzing danger: {e}")
        raise HTTPException(status_code=500, detail=f"Error analyzing image: {str(e)}")


@app.post("/api/analyze_danger_base64")
async def analyze_danger_base64(data: dict):
    """
    Analyze video frame from base64 encoded image for danger detection.
    Body: {"image": "base64_string"}
    """
    try:
        if "image" not in data:
            raise HTTPException(status_code=400, detail="Missing 'image' field in request body")
        
        # Decode base64 image
        image_base64 = data["image"]
        if image_base64.startswith("data:image"):
            # Remove data URL prefix if present
            image_base64 = image_base64.split(",")[1]
        
        image_bytes = base64.b64decode(image_base64)
        
        # Convert to PIL Image
        nparr = np.frombuffer(image_bytes, np.uint8)
        frame = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
        
        if frame is None:
            raise HTTPException(status_code=400, detail="Invalid image data")
        
        frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        pil_image = Image.fromarray(frame_rgb)
        
        # Prepare prompt for Gemini
        prompt = """
        Phân tích hình ảnh này từ video UAV (drone) và trả lời bằng tiếng Việt:
        
        1. Đếm số lượng người đang gặp nguy hiểm trong hình ảnh. Nguy hiểm có thể bao gồm:
           - Người đang ở gần vùng nguy hiểm (lửa, nước, vách đá, v.v.)
           - Người đang trong tình huống khẩn cấp
           - Người cần được cứu hộ
           - Người đang gặp tai nạn
        
        2. Mô tả chi tiết về video/hình ảnh này, bao gồm:
           - Cảnh quan và môi trường
           - Số lượng người có trong hình
           - Tình huống hiện tại
           - Mức độ nguy hiểm
           - Bất kỳ chi tiết quan trọng nào khác
        
        Trả lời theo định dạng JSON:
        {
            "so_nguoi_nguy_hiem": <số>,
            "mo_ta": "<mô tả chi tiết>",
            "muc_do_nguy_hiem": "<thấp/trung bình/cao>",
            "chi_tiet": "<các chi tiết bổ sung>"
        }
        """
        
        # Call Gemini API with image
        # Convert PIL image to bytes for API
        img_bytes = io.BytesIO()
        pil_image.save(img_bytes, format='JPEG')
        img_bytes.seek(0)
        img_data = img_bytes.read()
        
        # Prepare contents for Gemini API
        # Simple format: list of parts
        img_base64 = base64.b64encode(img_data).decode('utf-8')
        contents = [
            {"text": prompt},
            {
                "inline_data": {
                    "mime_type": "image/jpeg",
                    "data": img_base64
                }
            }
        ]
        
        # Call Gemini API
        # Try different model names in order
        response = None
        model_names = ["gemini-1.5-flash", "gemini-1.5-pro", "gemini-pro"]
        last_error = None
        
        for model_name in model_names:
            try:
                response = gemini_client.models.generate_content(
                    model=model_name,
                    contents=contents
                )
                print(f"Successfully called Gemini API with {model_name}")
                break
            except Exception as e:
                last_error = e
                print(f"Failed with {model_name}: {str(e)}")
                continue
        
        if response is None:
            error_msg = f"Failed to call Gemini API with all model names. Last error: {str(last_error)}"
            print(error_msg)
            raise Exception(error_msg)
        
        response_text = response.text
        
        # Parse JSON from response
        json_match = re.search(r'\{.*\}', response_text, re.DOTALL)
        if json_match:
            result = json.loads(json_match.group())
        else:
            result = {
                "so_nguoi_nguy_hiem": 0,
                "mo_ta": response_text,
                "muc_do_nguy_hiem": "không xác định",
                "chi_tiet": response_text
            }
        
        return JSONResponse(content={
            "success": True,
            "data": result,
            "raw_response": response_text
        })
        
    except Exception as e:
        print(f"Error analyzing danger: {e}")
        raise HTTPException(status_code=500, detail=f"Error analyzing image: {str(e)}")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
