from app.analyzers.rule_engine import RuleMetric


def evaluate_audio_presence(has_audio_expected: bool, probe_summary: dict) -> list[RuleMetric]:
    if not has_audio_expected:
        return []

    has_audio = bool(probe_summary.get("has_audio"))
    return [
        RuleMetric(
            check_item="audio_presence",
            actual_value={"has_audio": has_audio, "audio_codec": probe_summary.get("audio_codec")},
            threshold_value={"has_audio": True},
            passed=has_audio,
            failed_reason="Audio checks are enabled but no audio track exists." if not has_audio else None,
        )
    ]
