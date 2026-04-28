import subprocess

import pytest

from app.analyzers.ffmpeg_probe import ProbeError, probe_media


def test_probe_media_uses_configured_ffprobe_path(monkeypatch: pytest.MonkeyPatch) -> None:
    captured_command: list[str] = []

    def fake_run(command: list[str], **_: object) -> subprocess.CompletedProcess[str]:
        captured_command.extend(command)
        return subprocess.CompletedProcess(command, 0, stdout='{"streams": []}', stderr="")

    monkeypatch.setattr(subprocess, "run", fake_run)

    result = probe_media("rtsp://example.com/live", ffprobe_path="C:/ffmpeg/bin/ffprobe.exe")

    assert result == {"streams": []}
    assert captured_command[0] == "C:/ffmpeg/bin/ffprobe.exe"


def test_probe_media_reports_how_to_configure_missing_ffprobe() -> None:
    with pytest.raises(ProbeError) as exc_info:
        probe_media("rtsp://example.com/live", ffprobe_path="missing-ffprobe-for-test")

    message = str(exc_info.value)
    assert "ffprobe executable was not found" in message
    assert "FFPROBE_PATH" in message
