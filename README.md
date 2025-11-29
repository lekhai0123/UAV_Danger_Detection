# YOLO Real-time Video Detection

Ứng dụng web real-time phát hiện người (person detection) sử dụng YOLOv12n, FastAPI WebSocket và ReactJS.

## 📁 Cấu trúc thư mục

```
flood_realtime/
├── backend/
│   ├── main.py              # FastAPI server
│   ├── requirements.txt     # Python dependencies
│   └── models/
│       └── yolov12n.pt      # YOLO model (cần download)
├── frontend/
│   ├── package.json
│   ├── public/
│   │   └── index.html
│   └── src/
│       ├── index.js
│       ├── index.css
│       ├── App.js
│       └── components/
│           └── VideoSync.js
└── README.md
```

## 🚀 Hướng dẫn cài đặt

### 1. Cài đặt Backend

```bash
# Di chuyển vào thư mục backend
cd backend

# Tạo virtual environment (khuyến nghị)
python -m venv venv

# Kích hoạt virtual environment
# Windows:
venv\Scripts\activate
# Linux/Mac:
source venv/bin/activate

# Cài đặt dependencies
pip install -r requirements.txt

# Download YOLO model (nếu chưa có)
# Đặt file yolov12n.pt vào thư mục backend/models/
```

### 2. Cài đặt Frontend

```bash
# Di chuyển vào thư mục frontend
cd frontend

# Cài đặt dependencies
npm install

# Hoặc sử dụng yarn
yarn install
```

### 3. Download YOLO Model

Tải model YOLOv12n và đặt vào `backend/models/yolov12n.pt`

Hoặc sử dụng model YOLOv8n thay thế:
```python
# Ultralytics sẽ tự download nếu không tìm thấy
# Đổi trong main.py: model = YOLO("yolov8n.pt")
```

## ▶️ Chạy ứng dụng

### Terminal 1 - Backend (FastAPI)

```bash
cd backend

# Kích hoạt venv nếu cần
# Windows: venv\Scripts\activate
# Linux/Mac: source venv/bin/activate

# Chạy server
uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

Server sẽ chạy tại: `http://localhost:8000`

### Terminal 2 - Frontend (React)

```bash
cd frontend
npm install
npm start
```

React app sẽ chạy tại: `http://localhost:3000`

## 📖 Sử dụng

1. Mở browser tại `http://localhost:3000`
2. Click "Upload Video" hoặc kéo thả file video (.mp4, .webm, .mov)
3. Click "Play" để bắt đầu detection
4. Xem video gốc bên trái và video đã detect bên phải
5. Theo dõi FPS và Latency trên thanh stats

## 🔧 API Endpoints

### WebSocket

- **URL**: `ws://localhost:8000/ws/detect_video`
- **Input**: JPEG frame (binary)
- **Output**: JPEG frame với bounding boxes (binary)

### HTTP

- **GET** `/` - Health check
- **GET** `/health` - Status check

## ⚙️ Cấu hình

### Backend
- Model path: `models/yolov12n.pt`
- Detection class: 0 (person only)
- JPEG quality: 85%

### Frontend
- WebSocket URL: `ws://localhost:8000/ws/detect_video`
- JPEG quality: 85%

## 🎯 Tính năng

- ✅ Real-time person detection
- ✅ WebSocket streaming
- ✅ GPU acceleration (CUDA)
- ✅ Synchronized video display
- ✅ FPS & Latency monitoring
- ✅ Progress tracking
- ✅ Responsive UI
- ✅ Frame-by-frame processing

## 📋 Yêu cầu hệ thống

### Backend
- Python 3.8+
- NVIDIA GPU với CUDA (khuyến nghị)
- RAM: 8GB+

### Frontend
- Node.js 16+
- Modern browser (Chrome, Firefox, Edge)

## 🐛 Troubleshooting

### "CUDA not available"
- Kiểm tra NVIDIA driver đã cài đặt
- Cài đặt PyTorch với CUDA: `pip install torch torchvision --index-url https://download.pytorch.org/whl/cu118`

### "Model not found"
- Đảm bảo file `yolov12n.pt` nằm trong `backend/models/`
- Hoặc đổi model path trong `main.py`

### "WebSocket connection failed"
- Kiểm tra backend đang chạy tại port 8000
- Kiểm tra firewall không block port

### "Video not playing"
- Đảm bảo video codec được browser hỗ trợ
- Thử convert video sang H.264 MP4

## 📄 License

MIT License

