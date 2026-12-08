"""Tests for read_file start_line and end_line range support."""

from pathlib import Path

from santai_cli.core.chat import execute_tool


def test_read_file_line_ranges(tmp_path: Path) -> None:
    target = tmp_path / "notes" / "big.txt"
    target.parent.mkdir(parents=True)
    target.write_text("line1\nline2\nline3\nline4\nline5\n", encoding="utf-8")

    res = execute_tool(
        {
            "name": "read_file",
            "arguments": '{"filepath": "notes/big.txt", "start_line": 2, "end_line": 4}',
        },
        tmp_path,
    )
    assert res == "line2\nline3\nline4\n"

    err = execute_tool(
        {
            "name": "read_file",
            "arguments": '{"filepath": "notes/big.txt", "start_line": 4, "end_line": 2}',
        },
        tmp_path,
    )
    assert err.startswith("Error:")
