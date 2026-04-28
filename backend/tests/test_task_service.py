from app.services.task_service import mask_url


def test_mask_url_removes_credentials_and_query() -> None:
    masked = mask_url("rtsp://user:secret@example.com/live/main?token=abc")

    assert masked == "rtsp://***:***@example.com/live/main"


def test_mask_url_keeps_host_without_credentials() -> None:
    masked = mask_url("https://example.com/live/index.m3u8?token=abc")

    assert masked == "https://example.com/live/index.m3u8"
