# Setup Guide - Medical Supplies Tracker

## 🚨 Python Version Issue

You're using **Python 3.14**, which is very new and some packages (like `pydantic-core`) may not have pre-built wheels yet, causing build errors.

### Solution 1: Use Python 3.11 or 3.12 (Recommended)

This is the most reliable option:

```bash
# Check if you have Python 3.11 or 3.12 installed
python3.12 --version  # or python3.11

# If installed, create venv with specific Python version
cd backend
python3.12 -m venv venv  # or python3.11 -m venv venv
source venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt

# Then run the server
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

**To install Python 3.12 on macOS:**
```bash
# Using Homebrew
brew install python@3.12

# Then use it:
python3.12 -m venv venv
```

### Solution 2: Try Updated Requirements (Python 3.14)

The requirements.txt has been updated. Try:

```bash
cd backend
rm -rf venv  # Remove old venv if it exists
python3 -m venv venv
source venv/bin/activate
pip install --upgrade pip setuptools wheel
pip install -r requirements.txt
```

If you still get build errors with `pydantic-core`, try installing from pre-release:

```bash
pip install pydantic --pre --upgrade
pip install fastapi uvicorn[standard] sqlalchemy
```

### Solution 3: Use pip with Pre-built Wheels

Try installing without building from source:

```bash
pip install --only-binary :all: -r requirements.txt
```

Or install packages individually, skipping problematic ones temporarily:

```bash
pip install fastapi
pip install uvicorn[standard]
pip install sqlalchemy
pip install pydantic --upgrade
```

## ✅ Quick Start (Once Dependencies Install)

**Terminal 1 - Backend:**
```bash
cd /Users/vishnavramesh/cpp_projects/medical_supplies_tracker
cd backend
source venv/bin/activate  # if not already activated
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

**Terminal 2 - Frontend:**
```bash
cd /Users/vishnavramesh/cpp_projects/medical_supplies_tracker/frontend
python3 -m http.server 8080
```

**Browser:**
Open `http://localhost:8080`

## 🔍 Verify Installation

After backend starts, you should see:
- API running: `http://localhost:8000`
- API docs: `http://localhost:8000/docs`

The frontend should connect automatically to the backend.

## 📝 Notes

- The database (`medical_supplies.db`) is created automatically on first run
- University of Michigan location is added automatically
- CORS is enabled for all origins (fine for local development)
