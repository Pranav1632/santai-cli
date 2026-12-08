"""Tests for High-severity fixes (POSIX graph IDs, self-copy, cherry-pick security)."""

from pathlib import Path

import pytest
import typer
from fastapi import HTTPException

from santai_cli.commands.copy import copy
from santai_cli.commands.merge import merge
from santai_cli.core.project import SantaiProject, get_file_graph
from santai_cli.server.models import CherryPickRequest
from santai_cli.server.routes import _collect_files, _resolve_cherry_pick_target, api_cherry_pick


def test_file_graph_uses_posix_ids(tmp_path: Path) -> None:
    notes_dir = tmp_path / "notes"
    notes_dir.mkdir()
    (notes_dir / "a.md").write_text("See [b](b.md)", encoding="utf-8")
    (notes_dir / "b.md").write_text("Target note", encoding="utf-8")

    graph = get_file_graph(SantaiProject(root=tmp_path, name=tmp_path.name))
    node_ids = {n.id for n in graph.nodes}
    assert "notes/a.md" in node_ids
    assert "notes/b.md" in node_ids
    assert all("\\" not in nid for nid in node_ids)


def test_copy_rejects_destination_inside_source(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    for d in ("media", "notes", "chat-history"):
        (tmp_path / d).mkdir()
    monkeypatch.chdir(tmp_path)

    with pytest.raises(typer.Exit):
        copy(".", "backup")


def test_merge_rejects_destination_inside_source(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    p1 = tmp_path / "p1"
    p2 = tmp_path / "p2"
    for root in (p1, p2):
        for d in ("media", "notes", "chat-history"):
            (root / d).mkdir(parents=True)
    monkeypatch.chdir(tmp_path)

    with pytest.raises(typer.Exit):
        merge(str(p1), str(p2), "p1/merged")


def test_server_cherry_pick_blocks_traversal_and_sensitive_files(tmp_path: Path) -> None:
    src = tmp_path / "src"
    dst = tmp_path / "dst"
    src.mkdir()
    dst.mkdir()
    (src / ".env").write_text("OPENAI_API_KEY=sk-secret", encoding="utf-8")
    (src / "notes").mkdir()
    (src / "notes" / "ok.md").write_text("hello", encoding="utf-8")
    outside = tmp_path / "secret.txt"
    outside.write_text("top-secret", encoding="utf-8")

    with pytest.raises(HTTPException) as exc:
        _resolve_cherry_pick_target(src, "../secret.txt")
    assert exc.value.status_code == 403

    collected = _collect_files(src, src)
    assert Path(".env") not in collected
    assert Path("notes/ok.md") in collected

    import asyncio

    with pytest.raises(HTTPException) as exc2:
        asyncio.run(
            api_cherry_pick(
                CherryPickRequest(source=str(src), destination=str(dst), files=[".env"])
            )
        )
    assert exc2.value.status_code == 403
