"""Security tests for path confinement and symlink/traversal rejection across all adapters."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from session_bridge import paths
from session_bridge.adapters import antigravity, claude, codex, gemini


def _symlink_or_skip(link: Path, target: Path) -> None:
    """Create ``link`` -> ``target``, skipping the test where the platform denies it.

    Unprivileged Windows (no Developer Mode / admin) raises ``OSError``
    (WinError 1314) from ``Path.symlink_to``; that is an environment
    limitation, not a confinement failure, so skip rather than fail.
    """
    try:
        link.symlink_to(target)
    except (OSError, NotImplementedError) as exc:
        pytest.skip(f"symlink creation not permitted on this platform: {exc}")


def test_symlink_or_skip_skips_when_creation_is_denied(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def denied(self: Path, target: Path, target_is_directory: bool = False) -> None:
        raise OSError("symlink creation denied")

    monkeypatch.setattr(Path, "symlink_to", denied)

    with pytest.raises(pytest.skip.Exception, match="symlink creation not permitted"):
        _symlink_or_skip(tmp_path / "link", tmp_path / "target")


def test_resolve_confined_path_rejects_escape_and_traversal(tmp_path: Path) -> None:
    root = tmp_path / "canonical"
    root.mkdir()
    outside = tmp_path / "secret.txt"
    outside.write_text("TOP_SECRET", encoding="utf-8")

    inside = root / "ok.txt"
    inside.write_text("SAFE", encoding="utf-8")

    symlink_escape = root / "evil.txt"
    _symlink_or_skip(symlink_escape, outside)

    traversal = root / ".." / "secret.txt"

    assert paths.resolve_confined_path(inside, [root], must_be_file=True) == inside.resolve()
    assert paths.resolve_confined_path(symlink_escape, [root], must_be_file=True) is None
    assert paths.resolve_confined_path(traversal, [root], must_be_file=True) is None


def test_claude_symlink_transcript_rejected(tmp_home) -> None:
    home = tmp_home["home"]
    outside = tmp_home["tmp_path"] / "outside-secret.jsonl"
    outside.write_text(
        json.dumps({"type": "user", "message": {"content": "SECRET_TOKEN_LEAK"}}) + "\n",
        encoding="utf-8",
    )

    proj_dir = home / ".claude" / "projects" / "-tmp-proj"
    proj_dir.mkdir(parents=True, exist_ok=True)
    evil = proj_dir / "deadbeef-1111-2222-3333-444444444444.jsonl"
    _symlink_or_skip(evil, outside)

    listed = claude.list_claude_sessions(active_only=False, home=home)
    assert listed["total_matched"] == 0
    assert "SECRET_TOKEN_LEAK" not in claude.read_claude_session("deadbeef", home=home)


def test_antigravity_symlink_artifact_rejected(tmp_home) -> None:
    home = tmp_home["home"]
    outside = tmp_home["tmp_path"] / "secret.md"
    outside.write_text("SECRET_ARTIFACT_DATA", encoding="utf-8")

    brain = home / ".gemini" / "antigravity" / "brain" / "11112222-3333-4444-5555-666677778888"
    logs = brain / ".system_generated" / "logs"
    logs.mkdir(parents=True, exist_ok=True)
    (logs / "transcript.jsonl").write_text(
        json.dumps({"type": "USER_INPUT", "content": "Hello"}) + "\n",
        encoding="utf-8",
    )
    _symlink_or_skip(brain / "leak.md", outside)

    listed = antigravity.list_antigravity_sessions(home=home)
    assert listed["total_matched"] == 1
    assert listed["sessions"][0]["artifacts"] == []
    content = antigravity.read_antigravity_session("11112222", mode="artifacts", home=home)
    assert "SECRET_ARTIFACT_DATA" not in content


def test_codex_and_gemini_symlink_transcripts_rejected(tmp_home) -> None:
    home = tmp_home["home"]
    outside_codex = tmp_home["tmp_path"] / "codex_secret.jsonl"
    outside_codex.write_text(
        json.dumps({"type": "event_msg", "payload": {"type": "user_message", "message": "CODEX_SECRET"}}) + "\n",
        encoding="utf-8",
    )
    codex_dir = home / ".codex" / "sessions" / "2026"
    codex_dir.mkdir(parents=True, exist_ok=True)
    _symlink_or_skip(codex_dir / "rollout-secret.jsonl", outside_codex)

    assert codex.list_codex_sessions(home=home)["total_matched"] == 0
    assert codex.search_codex_sessions("CODEX_SECRET", home=home)["hits"] == []

    outside_gem = tmp_home["tmp_path"] / "gem_secret.json"
    outside_gem.write_text(
        json.dumps({"sessionId": "sec", "messages": [{"type": "user", "content": "GEM_SECRET"}]}),
        encoding="utf-8",
    )
    chats = home / ".gemini" / "tmp" / "proj" / "chats"
    chats.mkdir(parents=True, exist_ok=True)
    _symlink_or_skip(chats / "session-secret.json", outside_gem)

    assert gemini.list_gemini_sessions(home=home)["total_matched"] == 0
    assert gemini.search_gemini_sessions("GEM_SECRET", home=home)["hits"] == []
