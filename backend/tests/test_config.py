from sqlalchemy.engine import make_url

from app.core.config import normalize_database_url


def test_normalize_database_url_encodes_at_sign_in_password() -> None:
    database_url = (
        "mysql+pymysql://root:@Dahua2020@10.37.15.111:3306/"
        "redis_analysis?charset=utf8mb4"
    )

    normalized = normalize_database_url(database_url)
    parsed = make_url(normalized)

    assert normalized == (
        "mysql+pymysql://root:%40Dahua2020@10.37.15.111:3306/"
        "redis_analysis?charset=utf8mb4"
    )
    assert parsed.username == "root"
    assert parsed.password == "@Dahua2020"
    assert parsed.host == "10.37.15.111"


def test_normalize_database_url_does_not_double_encode_password() -> None:
    database_url = (
        "mysql+pymysql://root:%40Dahua2020@10.37.15.111:3306/"
        "redis_analysis?charset=utf8mb4"
    )

    assert normalize_database_url(database_url) == database_url


def test_normalize_database_url_keeps_urls_without_credentials() -> None:
    database_url = "sqlite:///./video_evaluation.db"

    assert normalize_database_url(database_url) == database_url
