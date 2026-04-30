"""Shared download and parsing helpers for official source files."""

from __future__ import annotations

import re
import tempfile
from pathlib import Path
from urllib.parse import urljoin

import pandas as pd
import requests


def download_file(
    url: str,
    destination: Path | None = None,
    *,
    expected_suffix: str | None = None,
    timeout: int = 60,
) -> Path:
    """Download a URL, following HTML wrappers when they link to the target file."""
    response = requests.get(url, timeout=timeout)
    response.raise_for_status()

    content_type = response.headers.get("content-type", "").lower()
    if "text/html" in content_type and expected_suffix:
        hrefs = re.findall(r'href=["\']([^"\']+)["\']', response.text, flags=re.IGNORECASE)
        for href in hrefs:
            if href.lower().endswith(expected_suffix.lower()):
                return download_file(urljoin(url, href), destination, timeout=timeout)

    if destination is None:
        suffix = expected_suffix or Path(url).suffix or ".bin"
        handle = tempfile.NamedTemporaryFile(delete=False, suffix=suffix)
        path = Path(handle.name)
        handle.close()
    else:
        destination.parent.mkdir(parents=True, exist_ok=True)
        path = destination

    path.write_bytes(response.content)
    return path


def read_excel(path: Path, *, header: int = 0, sheet_name=0) -> pd.DataFrame:
    """Read an Excel worksheet with string preservation."""
    return pd.read_excel(path, header=header, sheet_name=sheet_name, dtype=str).fillna("")


def normalize_title(value: str) -> str:
    """Normalize whitespace and remove trailing Census markers."""
    text = " ".join(str(value or "").split()).strip()
    if text.endswith("T") and len(text) > 1 and text[-2].isalpha():
        return text[:-1].strip()
    return text
