"""入力検証の仕様: どのURL形式を受け、何を弾くか。"""

import pytest

from yt_member_dl.input_validation import InvalidVideoUrl, extract_video_id


@pytest.mark.parametrize(
    ("url", "expected"),
    [
        ("https://www.youtube.com/watch?v=dQw4w9WgXcQ", "dQw4w9WgXcQ"),
        ("https://youtube.com/watch?v=dQw4w9WgXcQ&t=42s", "dQw4w9WgXcQ"),
        ("https://youtu.be/dQw4w9WgXcQ", "dQw4w9WgXcQ"),
        ("https://youtu.be/dQw4w9WgXcQ?si=abcdef", "dQw4w9WgXcQ"),
        ("https://www.youtube.com/shorts/dQw4w9WgXcQ", "dQw4w9WgXcQ"),
        ("https://www.youtube.com/live/dQw4w9WgXcQ", "dQw4w9WgXcQ"),
        ("https://www.youtube.com/embed/dQw4w9WgXcQ", "dQw4w9WgXcQ"),
        ("youtube.com/watch?v=dQw4w9WgXcQ", "dQw4w9WgXcQ"),  # スキーム無し
        ("  https://www.youtube.com/watch?v=dQw4w9WgXcQ  ", "dQw4w9WgXcQ"),  # 前後空白
    ],
)
def test_valid_video_urls(url, expected):
    assert extract_video_id(url) == expected


@pytest.mark.parametrize(
    "url",
    [
        "https://www.youtube.com/playlist?list=PL1234567890",
        "https://www.youtube.com/@somechannel",
        "https://www.youtube.com/feed/subscriptions",
    ],
)
def test_collection_urls_raise_collection_error(url):
    from yt_member_dl.input_validation import CollectionUrl

    with pytest.raises(CollectionUrl):
        extract_video_id(url)


@pytest.mark.parametrize(
    "url",
    [
        "",
        "https://example.com/watch?v=dQw4w9WgXcQ",
        "https://www.youtube.com/watch?v=short",  # ID長不足
        "https://www.youtube.com/watch?list=PL123",  # v 無し
    ],
)
def test_invalid_urls_rejected_with_friendly_message(url):
    with pytest.raises(InvalidVideoUrl) as e:
        extract_video_id(url)
    assert str(e.value)  # UIへそのまま出せる文言であること
