"""Narrow I/O boundaries for the other-station import pipeline.

The official listing and manifest are data, not trusted network or filesystem
instructions. Keep access within the specified project and official host.
"""
from __future__ import annotations

import hashlib
import http.client
import re
import urllib.request
from pathlib import Path
from urllib.parse import urlsplit

OFFICIAL_HOST = "tenki.city.hitachi.lg.jp"
MAX_SOURCE_BYTES = 64 * 1024 * 1024
READ_CHUNK_BYTES = 65536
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


def _header_values(headers, name: str) -> list[str]:
    if headers is None:
        return []
    if hasattr(headers, "get_all"):
        values = headers.get_all(name)
        return list(values) if values else []
    value = headers.get(name)
    return [] if value is None else [value]


def _parse_content_length(headers) -> int | None:
    """Validate and parse Content-Length when present.

    Rejects non-integer, negative, conflicting, or oversized declarations before
    reading the response body.
    """
    raw_values = _header_values(headers, "Content-Length")
    if not raw_values:
        return None
    parsed: set[int] = set()
    for raw in raw_values:
        text = str(raw).strip()
        if not re.fullmatch(r"\d+", text):
            raise ValueError(f"Invalid Content-Length header: {raw!r}")
        parsed.add(int(text))
    if len(parsed) != 1:
        raise ValueError(f"Conflicting Content-Length headers: {raw_values!r}")
    length = next(iter(parsed))
    if length > MAX_SOURCE_BYTES:
        raise ValueError("Official source exceeds download size limit")
    return length


def _is_chunked_transfer(headers) -> bool:
    """Return True when Transfer-Encoding declares chunked framing."""
    raw_values = _header_values(headers, "Transfer-Encoding")
    tokens = [
        token.strip().lower()
        for raw in raw_values
        for token in str(raw).split(",")
        if token.strip()
    ]
    return "chunked" in tokens


def fetch_official_bytes(url: str) -> bytes:
    """Fetch bytes from the official origin and verify transfer completeness.

    Python's http.client.HTTPResponse.read(amt) does not raise IncompleteRead on
    early EOF when an explicit byte count is passed. Without explicit length or
    chunked-framing checks, a mid-stream disconnect silently returns truncated
    bytes and can record a corrupt SHA-256 in source manifests.
    """
    validate_official_url(url)
    request = urllib.request.Request(
        url, headers={"User-Agent": "hitachi-weather-data/1.0"}
    )
    opener = urllib.request.build_opener(OfficialRedirectHandler())
    with opener.open(request, timeout=60) as response:
        validate_official_url(response.geturl())
        headers = getattr(response, "headers", None)
        expected_length = _parse_content_length(headers)
        chunked = _is_chunked_transfer(headers)
        if expected_length is None and not chunked:
            raise ValueError(
                "Official source response lacks Content-Length and chunked framing; "
                "cannot verify transfer completeness"
            )
        chunks: list[bytes] = []
        total = 0
        try:
            while True:
                remaining_allowance = (MAX_SOURCE_BYTES + 1) - total
                chunk = response.read(min(READ_CHUNK_BYTES, remaining_allowance))
                if not chunk:
                    break
                chunks.append(chunk)
                total += len(chunk)
                if total > MAX_SOURCE_BYTES:
                    raise ValueError("Official source exceeds download size limit")
        except http.client.IncompleteRead as error:
            raise ValueError(
                f"Incomplete official source response ({len(error.partial)} bytes read)"
            ) from error
    content = b"".join(chunks)
    if expected_length is not None and len(content) != expected_length:
        raise ValueError(
            f"Official source size mismatch: expected {expected_length} bytes, "
            f"got {len(content)} bytes"
        )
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
