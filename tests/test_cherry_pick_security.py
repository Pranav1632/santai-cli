"""Tests for cherry-pick path traversal and sensitive-file protections."""

import asyncio
from pathlib import Path

import pytest
from fastapi import HTTPException

from santai_cli.server.models import CherryPickRequest
from santai_cli.server.routes import (
    _collect_files,
    _resolve_cherry_pick_target,
    api_cherry_pick,
)


def test_cherry_pick_blocks_path_traversal_and_sensitive_files(tmp_path: Path) -> None:
    src = tmp_path / "src"
    dst = tmp_path / "dst"
    src.mkdir()
    dst.mkdir()
    (src / ".env").write_text("OPENAI_API_KEY=sk-secret", encoding="utf-8")
    (src / "notes").mkdir()
    (src / "notes" / "ok.md").write_text("hello", encoding="utf-8")
    (tmp_path / "secret.txt").write_text("top-secret", encoding="utf-8")

    with pytest.raises(HTTPException) as exc:
        _resolve_cherry_pick_target(src, "../secret.txt")
    assert exc.value.status_code == 403

    collected = _collect_files(src, src)
    assert Path(".env") not in collected
    assert Path("notes/ok.md") in collected

    with pytest.raises(HTTPException) as exc2:
        asyncio.run(
            api_cherry_pick(
                CherryPickRequest(source=str(src), destination=str(dst), files=[".env"])
            )
        )
    assert exc2.value.status_code == 403
