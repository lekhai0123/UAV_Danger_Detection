# Backend Tests

## Installation

Install test dependencies:

```bash
cd backend
pip install pytest pytest-asyncio httpx
```

Or use the install script:

```bash
chmod +x install_test_deps.sh
./install_test_deps.sh
```

## Running Tests

Run all tests:

```bash
pytest
```

Run with verbose output:

```bash
pytest -v
```

Run specific test file:

```bash
pytest tests/test_main.py
```

Run with coverage:

```bash
pytest --cov=backend --cov-report=html
```

## Test Structure

- `test_main.py` - Tests for main API endpoints
- `test_model_manager.py` - Tests for model management (requires model file)

## Notes

- Model tests will be skipped if model file (`yolo12x.pt` or `yolov8n.pt`) is not found
- WebSocket tests may fail if model is not loaded properly
- Make sure virtual environment is activated before running tests

