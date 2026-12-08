"""Tests for cross-platform POSIX path normalization in FileGraph."""

from pathlib import Path

from santai_cli.core.project import SantaiProject, get_file_graph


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
    assert any(
        e.source == "notes/a.md" and e.target == "notes/b.md" for e in graph.edges
    )
