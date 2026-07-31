#!/usr/bin/env bash

# Move to script directory
cd "$(dirname "$0")"

# Execute Universal Cross-Platform Launcher
if command -v python3 &> /dev/null; then
    python3 start.py
elif command -v python &> /dev/null; then
    python start.py
else
    echo "❌ Python is not installed. Please install Python 3.9+."
fi
