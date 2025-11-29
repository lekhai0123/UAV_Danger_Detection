#!/bin/bash
# Script to install test dependencies

echo "Installing test dependencies..."
pip install pytest pytest-asyncio httpx

echo "Test dependencies installed!"
echo "Run tests with: pytest"

