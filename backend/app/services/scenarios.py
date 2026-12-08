"""Loader for synthetic demonstration scenarios stored in data/demo_cases/."""

import json
from pathlib import Path
from typing import Any, Dict, List, Optional

from backend.app.config import ROOT_DIR

DEMO_CASES_DIR = ROOT_DIR / "data" / "demo_cases"


def list_scenarios() -> List[Dict[str, Any]]:
    """Return lightweight metadata + payloads for all synthetic demonstration scenarios."""
    if not DEMO_CASES_DIR.exists():
        return []
    scenarios: List[Dict[str, Any]] = []
    for path in sorted(DEMO_CASES_DIR.glob("scenario_*.json")):
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            scenarios.append(data)
        except Exception:
            continue
    return scenarios


def get_scenario(scenario_id: str) -> Optional[Dict[str, Any]]:
    """Return a single demonstration scenario by its id."""
    for sc in list_scenarios():
        if sc.get("id") == scenario_id:
            return sc
    return None
