import json
import subprocess
from fractions import Fraction
from typing import Any


class ProbeError(RuntimeError):
    pass


def _parse_rate(value: str | None) -> float | None:
    if not value or value == "0/0":
        return None
    try:
        return float(Fraction(value))
    except (ValueError, ZeroDivisionError):
        return None


def probe_media(
    source: str,
    timeout_seconds: int = 30,
    ffprobe_path: str = "ffprobe",
) -> dict[str, Any]:
    command = [
        ffprobe_path,
        "-v",
        "error",
        "-show_format",
        "-show_streams",
        "-print_format",
        "json",
        source,
    ]
    try:
        completed = subprocess.run(
            command,
            capture_output=True,
            text=True,
            timeout=timeout_seconds,
            check=False,
        )
    except FileNotFoundError as exc:
        raise ProbeError(
            f"ffprobe executable was not found: {ffprobe_path}. "
            "Install FFmpeg and add ffprobe to PATH, or set FFPROBE_PATH to the full "
            "ffprobe executable path."
        ) from exc
    except subprocess.TimeoutExpired as exc:
        raise ProbeError("ffprobe timed out") from exc

    if completed.returncode != 0:
        message = completed.stderr.strip() or "ffprobe failed"
        raise ProbeError(message)

    try:
        return json.loads(completed.stdout)
    except json.JSONDecodeError as exc:
        raise ProbeError("ffprobe returned invalid JSON") from exc


def summarize_probe(probe: dict[str, Any]) -> dict[str, Any]:
    streams = probe.get("streams", [])
    video_stream = next((stream for stream in streams if stream.get("codec_type") == "video"), None)
    audio_stream = next((stream for stream in streams if stream.get("codec_type") == "audio"), None)
    container_bitrate = probe.get("format", {}).get("bit_rate")
    video_bitrate = video_stream.get("bit_rate") if video_stream else None
    bitrate = video_bitrate or container_bitrate

    return {
        "width": video_stream.get("width") if video_stream else None,
        "height": video_stream.get("height") if video_stream else None,
        "fps": _parse_rate(video_stream.get("avg_frame_rate")) if video_stream else None,
        "bitrate_kbps": int(int(bitrate) / 1000) if bitrate else None,
        "duration_seconds": float(probe.get("format", {}).get("duration", 0) or 0),
        "has_video": video_stream is not None,
        "has_audio": audio_stream is not None,
        "video_codec": video_stream.get("codec_name") if video_stream else None,
        "audio_codec": audio_stream.get("codec_name") if audio_stream else None,
    }
