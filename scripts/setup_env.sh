#!/bin/bash
# Environment initialization script for Intelligent Customer Analytics Platform
set -e

echo "=== Initializing Intelligent Customer Analytics Development Environment ==="

if [ ! -f .env ]; then
  echo "Creating .env from .env.example..."
  cp .env.example .env
fi

echo "Creating Python virtual environment..."
python -m venv .venv
source .venv/bin/activate

echo "Installing Python dependencies..."
pip install --upgrade pip
pip install -r backend/requirements.txt
pip install -r backend/requirements-dev.txt
pip install -r ml/requirements.txt

echo "Installing Frontend dependencies..."
cd frontend
npm install
cd ..

echo "=== Environment Setup Complete! ==="
