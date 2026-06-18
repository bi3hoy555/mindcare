# tests/conftest.py
import pytest
import sys
from pathlib import Path

# Add ai-service root to path
sys.path.insert(0, str(Path(__file__).parent.parent))
