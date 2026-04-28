from app.analyzers.rule_engine import evaluate_basic_parameters, first_failure


def test_basic_parameters_pass_when_probe_matches_expectation() -> None:
    metrics = evaluate_basic_parameters(
        expectation={
            "width": 1920,
            "height": 1080,
            "fps": 25,
            "bitrate_kbps": 4000,
            "bitrate_tolerance": 0.25,
        },
        actual={"width": 1920, "height": 1080, "fps": 24, "bitrate_kbps": 4100, "has_audio": True},
        has_audio_expected=True,
    )

    assert first_failure(metrics) is None


def test_basic_parameters_fail_fast_identifies_resolution_first() -> None:
    metrics = evaluate_basic_parameters(
        expectation={
            "width": 1920,
            "height": 1080,
            "fps": 25,
            "bitrate_kbps": 4000,
            "bitrate_tolerance": 0.25,
        },
        actual={"width": 1280, "height": 720, "fps": 10, "bitrate_kbps": 1000, "has_audio": False},
        has_audio_expected=True,
    )

    failure = first_failure(metrics)
    assert failure is not None
    assert failure.check_item == "resolution"
