import io
import json

from cabin.config import Config
from cabin.hook import classify_notification, last_reply, line_for, read_payload


def test_read_payload_strips_bom():
    payload = read_payload(io.StringIO("﻿" + json.dumps({"a": 1})))
    assert payload == {"a": 1}


def test_read_payload_empty_is_empty_dict():
    assert read_payload(io.StringIO("")) == {}


def test_last_reply_returns_last_assistant_text(tmp_path):
    transcript = tmp_path / "t.jsonl"
    entries = [
        {"type": "assistant", "message": {"content": [{"type": "text", "text": "first"}]}},
        {"type": "user", "message": {"content": [{"type": "text", "text": "question"}]}},
        {"type": "assistant", "message": {"content": [
            {"type": "tool_use", "name": "x"},
            {"type": "text", "text": "second"},
        ]}},
    ]
    transcript.write_text("\n".join(json.dumps(e) for e in entries) + "\n", encoding="utf-8")
    assert last_reply(str(transcript)) == "second"


def test_classify_notification_permission_type():
    assert classify_notification({"notification_type": "permission_prompt"}) == "permission"


def test_classify_notification_permission_in_message():
    assert classify_notification({"message": "Claude needs Permission to run ls"}) == "permission"


def test_classify_notification_idle():
    assert classify_notification({"message": "Claude is waiting for your input"}) == "idle"


def test_line_for_stop_with_stop_hook_active_is_none():
    assert line_for("stop", {"stop_hook_active": True, "last_assistant_message": "hi"},
                    Config()) is None


def test_line_for_stop_uses_last_assistant_message():
    result = line_for("stop", {"last_assistant_message": "**Done.** All green."}, Config())
    assert result == ("Done. All green.", "done")


def test_line_for_notify_permission():
    payload = {"message": "Permission needed", "notification_type": "permission_prompt"}
    assert line_for("notify", payload, Config()) == ("Permission needed", "permission")


def test_line_for_notify_idle():
    assert line_for("notify", {"message": "Waiting on you"}, Config()) == (
        "Waiting on you", "idle")


def test_line_for_empty_message_is_none():
    assert line_for("notify", {}, Config()) is None
