#!/usr/bin/python3
"""PS3 Controller Fixer Python runner (called by launcher with pkexec)."""
import sys
import os

# Add the installation directory to Python path
sys.path.insert(0, '/usr/local/lib/ps3-controller-fixer')

# Set up environment
os.environ.setdefault('QT_QPA_PLATFORM', 'xcb')

# Import and run
from src.main import main

if __name__ == '__main__':
    sys.exit(main())
