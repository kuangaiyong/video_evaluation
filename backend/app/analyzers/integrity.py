from app.analyzers.rule_engine import RuleMetric


def evaluate_probe_integrity(probe_summary: dict) -> list[RuleMetric]:
    has_video = bool(probe_summary.get("has_video"))
    return [
        RuleMetric(
            check_item="media_probe",
            actual_value={
                "has_video": has_video,
                "video_codec": probe_summary.get("video_codec"),
                "duration_seconds": probe_summary.get("duration_seconds"),
            },
            threshold_value={"has_video": True},
            passed=has_video,
            failed_reason="No decodable video stream was found." if not has_video else None,
        )
    ]
