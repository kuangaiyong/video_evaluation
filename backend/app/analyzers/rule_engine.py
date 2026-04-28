from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class RuleMetric:
    check_item: str
    actual_value: dict[str, Any]
    threshold_value: dict[str, Any]
    passed: bool
    confidence: float = 1.0
    failed_reason: str | None = None
    window_start_seconds: float | None = None
    window_end_seconds: float | None = None


def evaluate_basic_parameters(
    expectation: dict[str, Any],
    actual: dict[str, Any],
    has_audio_expected: bool,
) -> list[RuleMetric]:
    metrics: list[RuleMetric] = []

    width_ok = actual.get("width") == expectation.get("width")
    height_ok = actual.get("height") == expectation.get("height")
    metrics.append(
        RuleMetric(
            check_item="resolution",
            actual_value={"width": actual.get("width"), "height": actual.get("height")},
            threshold_value={"width": expectation.get("width"), "height": expectation.get("height")},
            passed=bool(width_ok and height_ok),
            failed_reason="Resolution does not match expectation."
            if not (width_ok and height_ok)
            else None,
        )
    )

    expected_fps = float(expectation.get("fps") or 0)
    actual_fps = actual.get("fps")
    fps_floor = expected_fps * 0.9
    fps_ok = actual_fps is not None and float(actual_fps) >= fps_floor
    metrics.append(
        RuleMetric(
            check_item="fps",
            actual_value={"fps": actual_fps},
            threshold_value={"min_fps": fps_floor, "expected_fps": expected_fps},
            passed=bool(fps_ok),
            failed_reason="Frame rate is below allowed threshold." if not fps_ok else None,
        )
    )

    expected_bitrate = int(expectation.get("bitrate_kbps") or 0)
    tolerance = float(expectation.get("bitrate_tolerance", 0.25))
    min_bitrate = expected_bitrate * (1 - tolerance)
    max_bitrate = expected_bitrate * (1 + tolerance)
    actual_bitrate = actual.get("bitrate_kbps")
    bitrate_ok = (
        actual_bitrate is not None and min_bitrate <= float(actual_bitrate) <= max_bitrate
    )
    metrics.append(
        RuleMetric(
            check_item="bitrate",
            actual_value={"bitrate_kbps": actual_bitrate},
            threshold_value={
                "min_bitrate_kbps": min_bitrate,
                "max_bitrate_kbps": max_bitrate,
                "expected_bitrate_kbps": expected_bitrate,
            },
            passed=bool(bitrate_ok),
            failed_reason="Bitrate is outside allowed tolerance." if not bitrate_ok else None,
        )
    )

    if has_audio_expected:
        audio_ok = bool(actual.get("has_audio"))
        metrics.append(
            RuleMetric(
                check_item="audio_track",
                actual_value={"has_audio": actual.get("has_audio")},
                threshold_value={"has_audio": True},
                passed=audio_ok,
                failed_reason="Expected audio track was not found." if not audio_ok else None,
            )
        )

    return metrics


def first_failure(metrics: list[RuleMetric]) -> RuleMetric | None:
    return next((metric for metric in metrics if not metric.passed), None)
