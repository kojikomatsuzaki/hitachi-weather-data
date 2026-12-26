"""Narrow I/O boundaries for the other-station import pipeline.

The official listing and manifest are data, not trusted network or filesystem
instructions. Keep access within the specified project and official host.
"""
from __future__ import annotations

import hashlib
import re
import urllib.request
from pathlib import Path
from urllib.parse import urlsplit

OFFICIAL_HOST = "tenki.city.hitachi.lg.jp"
MAX_SOURCE_BYTES = 64 * 1024 * 1024
ALLOWED_WRITE_SUBTREES = frozenset({"build", "data", "docs/data", "metadata", "metadata/sources", "reports"})


def validate_station_id(station_id: str) -> None:
    if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", station_id):
        raise ValueError(f"Invalid station ID: {station_id!r}")


def validate_year(year: int) -> None:
    if not 1900 <= year <= 9999:
        raise ValueError(f"Invalid observation year: {year!r}")


def checked_path(root: Path, path: Path) -> Path:
    """Reject traversal and symbolic links; preserve paths for relative reporting.

    This is a project-level guard, not an OS sandbox or a defense against a
    concurrent attacker changing the filesystem between validation and I/O.
    """
    root = root.resolve()
    path = path.absolute()
    try:
        relative = path.relative_to(root)
        path.resolve().relative_to(root)
    except ValueError as error:
        raise ValueError(f"Path outside repository: {path}") from error
    if ".." in relative.parts or ".git" in relative.parts:
        raise ValueError(f"Path traversal or Git internal path: {path}")
    current = root
    for part in relative.parts:
        current /= part
        if current.is_symlink():
            raise ValueError(f"Symbolic link not allowed: {current}")
    return path


def checked_write_path(root: Path, path: Path, subtree: str) -> Path:
    """Restrict writes to the caller's specific, explicitly allowed subtree."""
    if subtree not in ALLOWED_WRITE_SUBTREES:
        raise ValueError(f"Unknown write subtree: {subtree!r}")
    path = checked_path(root, path)
    allowed_root = root.resolve() / subtree
    if not path.is_relative_to(allowed_root):
        raise ValueError(f"Write outside allowed subtree {subtree}: {path}")
    return path


def validate_official_url(url: str) -> None:
    """Only HTTPS to the exact official host, including on every redirect."""
    parts = urlsplit(url)
    if (
        parts.scheme != "https"
        or parts.hostname != OFFICIAL_HOST
        or parts.netloc not in (OFFICIAL_HOST, f"{OFFICIAL_HOST}:443")
        or parts.fragment
        or any(ord(character) < 32 or ord(character) == 127 for character in url)
    ):
        raise ValueError(f"URL outside official HTTPS origin: {url!r}")


class OfficialRedirectHandler(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, request, fp, code, msg, headers, newurl):
        validate_official_url(newurl)
        return super().redirect_request(request, fp, code, msg, headers, newurl)


def fetch_official_bytes(url: str) -> bytes:
    validate_official_url(url)
    request = urllib.request.Request(
        url, headers={"User-Agent": "hitachi-weather-data/1.0"}
    )
    opener = urllib.request.build_opener(OfficialRedirectHandler())
    with opener.open(request, timeout=60) as response:
        validate_official_url(response.geturl())
        content = response.read(MAX_SOURCE_BYTES + 1)
    if len(content) > MAX_SOURCE_BYTES:
        raise ValueError("Official source exceeds download size limit")
    return content


def download_verified_source(root: Path, path: Path, url: str, expected_sha256: str) -> None:
    """Only create a new local source after matching its declared hash."""
    path = checked_write_path(root, path, "build")
    validate_official_url(url)
    if not re.fullmatch(r"[0-9a-f]{64}", expected_sha256):
        raise ValueError("Invalid source SHA-256")
    content = fetch_official_bytes(url)
    if hashlib.sha256(content).hexdigest() != expected_sha256:
        raise ValueError("Downloaded source SHA-256 mismatch")
    with path.open("xb") as source_file:
        source_file.write(content)
