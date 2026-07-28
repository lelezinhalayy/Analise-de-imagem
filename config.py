from __future__ import annotations

import os
from pathlib import Path


PROJECT_ROOT: Path = Path(__file__).resolve().parent
DOCUMENTS_DIR: Path = PROJECT_ROOT / "documents"
RESULTS_DIR: Path = PROJECT_ROOT / "results"
SCREENSHOTS_DIR: Path = PROJECT_ROOT / "screenshots"
SUPPORTED_EXTENSIONS: frozenset[str] = frozenset({".png", ".jpg", ".jpeg"})
DEFAULT_AWS_REGION: str = os.getenv("AWS_REGION", os.getenv("AWS_DEFAULT_REGION", "us-east-1"))


def get_aws_region(region: str | None) -> str:
    return region or DEFAULT_AWS_REGION
