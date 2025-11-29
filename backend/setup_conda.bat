@echo off
echo ========================================
echo Setting up Conda Environment
echo ========================================
echo.

REM Check if conda is available
where conda >nul 2>&1
if errorlevel 1 (
    echo ERROR: Conda is not in PATH
    echo Trying to use Anaconda3 installation...
    set CONDA_PATH=C:\Users\ADMIN\Anaconda3\Scripts\conda.exe
    if not exist "%CONDA_PATH%" (
        echo ERROR: Conda not found at %CONDA_PATH%
        echo Please install Anaconda or Miniconda first
        pause
        exit /b 1
    )
) else (
    set CONDA_PATH=conda
)

echo Creating conda environment 'uav_danger_detection'...
%CONDA_PATH% create -n uav_danger_detection python=3.11 -y

if errorlevel 1 (
    echo ERROR: Failed to create conda environment
    pause
    exit /b 1
)

echo.
echo Installing dependencies...
%CONDA_PATH% run -n uav_danger_detection pip install -r requirements.txt

echo.
echo ========================================
echo Conda environment created successfully!
echo ========================================
echo.
echo To activate the environment, run:
echo   conda activate uav_danger_detection
echo.
echo Or use:
echo   C:\Users\ADMIN\Anaconda3\Scripts\activate.bat uav_danger_detection
echo.
pause

