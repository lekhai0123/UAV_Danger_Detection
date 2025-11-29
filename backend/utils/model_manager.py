"""
Model management with caching and warm-up
"""
import torch
from ultralytics import YOLO
from backend.config import settings
from backend.utils.logger import logger

class ModelManager:
    """Manages YOLO model with caching and optimization"""
    
    def __init__(self):
        self.model = None
        self.device = None
        self._load_model()
    
    def _load_model(self):
        """Load and optimize model"""
        try:
            logger.info(f"Loading model: {settings.model_path}")
            self.model = YOLO(settings.model_path)
            
            # Determine device
            if settings.model_device:
                self.device = settings.model_device
            else:
                self.device = "cuda" if torch.cuda.is_available() else "cpu"
            
            # Move model to device
            self.model.to(self.device)
            logger.info(f"Model loaded on: {self.device}")
            
            # Warm-up model
            self._warmup()
            
        except Exception as e:
            logger.error(f"Failed to load model: {e}")
            raise
    
    def _warmup(self):
        """Warm-up model with dummy input"""
        try:
            logger.info("Warming up model...")
            dummy_input = torch.zeros((1, 3, 640, 640)).to(self.device)
            _ = self.model.predict(dummy_input, verbose=False)
            logger.info("Model warm-up completed")
        except Exception as e:
            logger.warning(f"Model warm-up failed: {e}")
    
    def predict(self, frame, **kwargs):
        """Run prediction with error handling"""
        try:
            return self.model(frame, **kwargs)
        except Exception as e:
            logger.error(f"Prediction error: {e}")
            raise
    
    def get_device(self):
        """Get current device"""
        return self.device

# Global model manager instance
model_manager = ModelManager()