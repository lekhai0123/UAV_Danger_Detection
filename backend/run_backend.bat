@echo off
echo ========================================
echo Starting UAV Danger Detection Backend
echo ========================================
echo.

REM Check if conda environment exists
if exist "C:\Users\ADMIN\Anaconda3\envs\uav_danger_detection" (
    echo Using Conda environment: uav_danger_detection
    echo.
    call C:\Users\ADMIN\Anaconda3\Scripts\activate.bat uav_danger_detection
    python main.py
) else (
    echo Conda environment not found. Checking for venv...
    if exist "venv\Scripts\activate.bat" (
        echo Using venv environment...
        call venv\Scripts\activate.bat
        python main.py
    ) else (
        echo ERROR: No Python environment found!
        echo Please create conda environment first:
        echo   conda create -n uav_danger_detection python=3.11 -y
        echo   conda activate uav_danger_detection
        echo   pip install -r requirements.txt
        pause
        exit /b 1
    )
)

