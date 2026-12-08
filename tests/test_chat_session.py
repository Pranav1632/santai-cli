"""Tests for ChatSession multi-turn message and tool-call ordering."""

from pathlib import Path

from santai_cli.core.chat import ChatMessage, ChatSession, execute_tool


def _record_sample_tool_turn(
    session: ChatSession,
    call_id: str,
    name: str,
    arguments: str,
    result: str,
) -> None:
    tool_call = {"id": call_id, "name": name, "arguments": arguments}
    session.add_tool_turn([tool_call], [(name, tool_call, result)])


def test_anthropic_multi_turn_preserves_chronological_order() -> None:
    session = ChatSession(system_prompt="You are helpful.")
    session.add_user_message("Create notes/todo.md")
    _record_sample_tool_turn(
        session,
        call_id="tc_1",
        name="write_file",
        arguments='{"filepath": "notes/todo.md", "content": "Buy milk"}',
        result="OK: wrote 8 bytes to notes/todo.md",
    )
    session.add_assistant_message("Created notes/todo.md.")
    session.add_user_message("Now add Buy eggs")

    msgs = session.to_anthropic_messages()

    assert [m["role"] for m in msgs] == [
        "user",
        "assistant",
        "user",
        "assistant",
        "user",
    ]
    assert msgs[0]["content"] == "Create notes/todo.md"
    assert msgs[1]["content"][0]["type"] == "tool_use"
    assert msgs[1]["content"][0]["id"] == "tc_1"
    assert msgs[2]["content"][0]["type"] == "tool_result"
    assert msgs[2]["content"][0]["tool_use_id"] == "tc_1"
    assert msgs[3]["content"] == "Created notes/todo.md."
    assert msgs[4]["content"] == "Now add Buy eggs"


def test_openai_multi_turn_preserves_chronological_order() -> None:
    session = ChatSession(system_prompt="You are helpful.")
    session.add_user_message("Create notes/todo.md")
    _record_sample_tool_turn(
        session,
        call_id="call_1",
        name="write_file",
        arguments='{"filepath": "notes/todo.md", "content": "Buy milk"}',
        result="OK: wrote 8 bytes to notes/todo.md",
    )
    session.add_assistant_message("Created notes/todo.md.")
    session.add_user_message("Now add Buy eggs")

    msgs = session.to_openai_messages()

    assert [m["role"] for m in msgs] == [
        "system",
        "user",
        "assistant",
        "tool",
        "assistant",
        "user",
    ]
    assert msgs[0]["content"] == "You are helpful."
    assert msgs[1]["content"] == "Create notes/todo.md"
    assert msgs[2]["tool_calls"][0]["id"] == "call_1"
    assert msgs[3]["tool_call_id"] == "call_1"
    assert msgs[4]["content"] == "Created notes/todo.md."
    assert msgs[5]["content"] == "Now add Buy eggs"


def test_direct_messages_append_and_clear() -> None:
    session = ChatSession(system_prompt="Keep me")
    session.messages.append(ChatMessage(role="user", content="Restored user"))
    session.messages.append(ChatMessage(role="assistant", content="Restored reply"))
    session.add_user_message("Follow-up")

    msgs = session.to_anthropic_messages()
    assert [m["content"] for m in msgs] == [
        "Restored user",
        "Restored reply",
        "Follow-up",
    ]

    session.clear()
    assert session.messages == []
    assert session.tool_turns == []
    assert session.to_anthropic_messages() == []
    assert session.to_openai_messages() == [{"role": "system", "content": "Keep me"}]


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
