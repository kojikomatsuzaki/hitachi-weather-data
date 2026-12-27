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
    target = name.lower()
    if isinstance(headers, dict):
        matched: list[str] = []
        for key, value in headers.items():
            if str(key).lower() == target and value is not None:
                if isinstance(value, (list, tuple)):
                    matched.extend(str(item) for item in value)
                else:
                    matched.append(str(value))
        return matched
    value = headers.get(name)
    return [] if value is None else [str(value)]


def _validate_http_status(response) -> None:
    """Allow only HTTP 200 OK full-resource responses (reject 206 Partial Content, etc.)."""
    status = getattr(response, "status", None)
    if not isinstance(status, int) and hasattr(response, "getcode"):
        status = response.getcode()
    if isinstance(status, bool) or status != 200:
        raise ValueError(
            f"Official source must return HTTP 200 OK; got status {status!r}"
        )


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


def _parse_transfer_encoding(headers) -> list[str]:
    """Return normalized Transfer-Encoding tokens, rejecting empty/malformed declarations."""
    raw_values = _header_values(headers, "Transfer-Encoding")
    if not raw_values:
        return []
    tokens = [
        token.strip().lower()
        for raw in raw_values
        for token in str(raw).split(",")
        if token.strip()
    ]
    if not tokens:
        raise ValueError(f"Invalid Transfer-Encoding header: {raw_values!r}")
    return tokens


def fetch_official_bytes(url: str) -> bytes:
    """Fetch bytes from the official origin and verify transfer completeness.

    Python's http.client.HTTPResponse.read(amt) does not raise IncompleteRead on
    early EOF when an explicit byte count is passed. Additionally, partial
    responses (HTTP 206 / Content-Range) or compound/unsupported Transfer-Encoding
    headers (e.g. 'gzip, chunked' where HTTPResponse.chunked remains False) can
    mislead naive length checks into accepting incomplete or undecoded bytes.
    """
    validate_official_url(url)
    request = urllib.request.Request(
        url, headers={"User-Agent": "hitachi-weather-data/1.0"}
    )
    opener = urllib.request.build_opener(OfficialRedirectHandler())
    with opener.open(request, timeout=60) as response:
        validate_official_url(response.geturl())
        _validate_http_status(response)
        headers = getattr(response, "headers", None)
        if _header_values(headers, "Content-Range"):
            raise ValueError(
                "Partial official source response (Content-Range) is not allowed"
            )
        expected_length = _parse_content_length(headers)
        te_tokens = _parse_transfer_encoding(headers)
        if te_tokens:
            if expected_length is not None:
                raise ValueError(
                    "Conflicting framing headers: both Transfer-Encoding and "
                    "Content-Length are present"
                )
            if te_tokens != ["chunked"]:
                raise ValueError(
                    f"Unsupported or compound Transfer-Encoding: {te_tokens!r}"
                )
            # Ensure Python's HTTPResponse actually enabled chunked decoding.
            if getattr(response, "chunked", False) is not True:
                raise ValueError(
                    "Transfer-Encoding declared chunked, but HTTPResponse is not "
                    "decoding chunked framing"
                )
        else:
            if expected_length is None:
                raise ValueError(
                    "Official source response lacks Content-Length and chunked framing; "
                    "cannot verify transfer completeness"
                )
            if getattr(response, "chunked", False) is True:
                raise ValueError(
                    "Unexpected chunked framing without Transfer-Encoding: chunked"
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
