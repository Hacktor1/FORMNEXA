"""Stripped-out health helper module. Functionality now lives in
`app/api/health.py` (sync version). Kept for reference only.
"""
from typing import Any

# Imported by app/api/__init__.py (re-exported).
SysHealth = dict[str, Any]
