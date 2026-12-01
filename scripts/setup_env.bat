@echo off
REM Windows environment initialization script for Intelligent Customer Analytics Platform

echo === Initializing Intelligent Customer Analytics Development Environment ===

if not exist .env (
  echo Creating .env from .env.example...
  copy .env.example .env
)

echo Creating Python virtual environment...
python -m venv .venv
call .venv\Scripts\activate.bat

echo Installing Python dependencies...
python -m pip install --upgrade pip
pip install -r backend\requirements.txt
pip install -r backend\requirements-dev.txt
pip install -r ml\requirements.txt

echo Installing Frontend dependencies...
cd frontend
call npm install
cd ..

echo === Environment Setup Complete! ===
