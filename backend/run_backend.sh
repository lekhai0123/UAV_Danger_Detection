#!/bin/bash

echo "========================================"
echo "Starting UAV Danger Detection Backend"
echo "========================================"
echo ""

# Check if conda environment exists
if [ -d "$HOME/Anaconda3/envs/uav_danger_detection" ] || [ -d "/c/Users/ADMIN/Anaconda3/envs/uav_danger_detection" ]; then
    echo "Using Conda environment: uav_danger_detection"
    echo ""
    source "$HOME/Anaconda3/etc/profile.d/conda.sh" 2>/dev/null || source "/c/Users/ADMIN/Anaconda3/etc/profile.d/conda.sh" 2>/dev/null
    conda activate uav_danger_detection
    python main.py
elif [ -f "venv/bin/activate" ]; then
    echo "Using venv environment..."
    source venv/bin/activate
    python main.py
else
    echo "ERROR: No Python environment found!"
    echo "Please create conda environment first:"
    echo "  conda create -n uav_danger_detection python=3.11 -y"
    echo "  conda activate uav_danger_detection"
    echo "  pip install -r requirements.txt"
    exit 1
fi

