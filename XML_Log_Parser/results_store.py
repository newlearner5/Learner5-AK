from __future__ import annotations

import json
import os
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


RESULTS_FILE = Path(__file__).parent / "results" / "latest_results.json"


def save_latest_results(
    source_file: str,
    rows: list[dict[str, str]],
    missing_categories: list[str],
    destination: Path = RESULTS_FILE,
    result_type: str = "categorized_fields",
) -> None:
    payload: dict[str, Any] = {
        "source_file": Path(source_file).name,
        "processed_at": datetime.now(timezone.utc).isoformat(),
        "result_type": result_type,
        "rows": rows,
        "missing_categories": missing_categories,
    }
    destination.parent.mkdir(parents=True, exist_ok=True)

    temporary_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            dir=destination.parent,
            prefix=".latest_results_",
            suffix=".tmp",
            delete=False,
        ) as temporary_file:
            temporary_path = Path(temporary_file.name)
            json.dump(payload, temporary_file, ensure_ascii=False, indent=2)
            temporary_file.write("\n")
        os.replace(temporary_path, destination)
    finally:
        if temporary_path is not None and temporary_path.exists():
            temporary_path.unlink()
