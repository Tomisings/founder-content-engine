from __future__ import annotations

import json
import os
import sysconfig
from pathlib import Path
from typing import Any


PROJECT_ROOT = Path(__file__).resolve().parents[2]


def load_config(name: str, root: Path | None = None) -> dict[str, Any]:
    """Load JSON-compatible YAML without adding a runtime dependency."""
    filename = f"{name}.yaml"
    candidates = []
    if root:
        candidates.append(root / "config" / filename)
    else:
        if configured := os.environ.get("FCE_CONFIG_DIR"):
            candidates.append(Path(configured) / filename)
        candidates.extend((
            PROJECT_ROOT / "config" / filename,
            Path(sysconfig.get_path("data")) / "config" / filename,
            Path.cwd() / "config" / filename,
        ))
    for path in candidates:
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except FileNotFoundError:
            continue
        except json.JSONDecodeError as exc:
            raise RuntimeError(f"Invalid JSON-compatible YAML in {path}: {exc}") from exc
    raise RuntimeError(f"Missing configuration {filename}; checked: {', '.join(map(str, candidates))}")
