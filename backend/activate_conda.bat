@echo off
echo Activating conda environment 'uav_danger_detection'...
call C:\Users\ADMIN\Anaconda3\Scripts\activate.bat uav_danger_detection
echo.
echo Conda environment activated!
echo.
echo You can now run the backend with:
echo   python main.py
echo.
echo Or install/update dependencies with:
echo   pip install -r requirements.txt
echo.
echo To deactivate, run: conda deactivate
cmd /k

