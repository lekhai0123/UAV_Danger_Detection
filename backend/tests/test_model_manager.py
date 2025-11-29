"""
Tests for model manager
"""
import pytest
import os

# Skip model tests if model file doesn't exist (for CI/CD)
MODEL_EXISTS = os.path.exists("yolo12x.pt") or os.path.exists("yolov8n.pt")

@pytest.mark.skipif(not MODEL_EXISTS, reason="Model file not found")
def test_model_loaded():
    """Test that model is loaded"""
    from backend.utils.model_manager import model_manager
    assert model_manager.model is not None

@pytest.mark.skipif(not MODEL_EXISTS, reason="Model file not found")
def test_device_detection():
    """Test device detection"""
    from backend.utils.model_manager import model_manager
    device = model_manager.get_device()
    assert device in ["cuda", "cpu"]