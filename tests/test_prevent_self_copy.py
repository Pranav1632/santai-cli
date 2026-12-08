"""Tests for preventing recursive self-copy in copy and merge commands."""

from pathlib import Path

import pytest
import typer

from santai_cli.commands.copy import copy
from santai_cli.commands.merge import merge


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
