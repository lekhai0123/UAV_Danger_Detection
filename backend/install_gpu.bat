@echo off
echo ========================================
echo Installing PyTorch with CUDA Support
echo ========================================
echo.

REM Activate conda environment
call C:\Users\ADMIN\Anaconda3\Scripts\activate.bat uav_danger_detection

echo Uninstalling old PyTorch (CPU version)...
pip uninstall torch torchvision torchaudio -y

echo.
echo Installing PyTorch with CUDA 12.1...
echo This may take a few minutes...
echo.

pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu121

echo.
echo ========================================
echo Installation complete!
echo ========================================
echo.
echo Verifying installation...
python -c "import torch; print('PyTorch version:', torch.__version__); print('CUDA available:', torch.cuda.is_available()); print('CUDA version:', torch.version.cuda if torch.cuda.is_available() else 'N/A'); print('GPU:', torch.cuda.get_device_name(0) if torch.cuda.is_available() else 'N/A')"

echo.
pause

