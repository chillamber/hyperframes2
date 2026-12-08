"""Fail if anything that looks like a Meta access token is in the repo or in out/."""

from __future__ import annotations

import subprocess
from pathlib import Path

from adgen.config import TOKEN_RE

REPO = Path(__file__).resolve().parents[1]
TEXT_SUFFIXES = {".py", ".md", ".yaml", ".yml", ".csv", ".json", ".toml", ".txt", ".env", ""}


def _files() -> list[Path]:
    tracked = subprocess.run(
        ["git", "ls-files", "--cached", "--others", "--exclude-standard"],
        cwd=REPO,
        capture_output=True,
        text=True,
        check=True,
    ).stdout.split()
    files = [REPO / f for f in tracked]
    out = REPO / "out"
    if out.is_dir():
        files += [p for p in out.rglob("*") if p.is_file()]
    return [p for p in files if p.is_file() and p.suffix.lower() in TEXT_SUFFIXES]


def test_no_meta_tokens_in_repo_or_outputs():
    hits = []
    for p in _files():
        text = p.read_text(encoding="utf-8", errors="ignore")
        if TOKEN_RE.search(text):
            hits.append(str(p.relative_to(REPO)))
    assert hits == [], f"possible Meta token in: {hits}"
