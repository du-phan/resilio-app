"""Verify the integrity of the curated swimming source archive."""

import hashlib
import re
from pathlib import Path

SWIMMING = Path(__file__).resolve().parents[2] / "docs" / "coaching" / "swimming"
ARCHIVE = SWIMMING / "official-sources"


def test_swim_archive_contains_only_catalogued_and_verified_pdfs():
    catalogue = (SWIMMING / "sources.md").read_text()
    recorded_paths = set()
    for entry in (ARCHIVE / "SHA256SUMS").read_text().splitlines():
        digest, relative_path = entry.split("  ", maxsplit=1)
        assert re.fullmatch(r"[a-f0-9]{64}", digest), entry
        path = ARCHIVE / relative_path
        assert path.resolve().is_relative_to(ARCHIVE), entry
        assert path.suffix == ".pdf" and relative_path not in recorded_paths, entry
        assert f"(official-sources/{relative_path})" in catalogue, entry
        content = path.read_bytes()
        assert content.startswith(b"%PDF-"), entry
        assert hashlib.sha256(content).hexdigest() == digest, entry
        recorded_paths.add(relative_path)

    assert recorded_paths
    assert recorded_paths == {
        path.relative_to(ARCHIVE).as_posix()
        for path in ARCHIVE.rglob("*")
        if path.is_file() and path.name != "SHA256SUMS"
    }
