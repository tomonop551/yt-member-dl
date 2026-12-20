"""pick(): 番号指定の解釈仕様。"""

import pytest

from yt_member_dl.catalog import VideoEntry, pick

ENTRIES = [VideoEntry(index=i, video_id=f"id{i}", title=f"t{i}", url=f"u{i}", duration=None) for i in range(1, 6)]


def test_all_keyword():
    assert pick(ENTRIES, "all") == ENTRIES
    assert pick(ENTRIES, "A") == ENTRIES


def test_single_and_comma():
    got = pick(ENTRIES, "1,3")
    assert [e.index for e in got] == [1, 3]


def test_range_inclusive_and_sorted():
    got = pick(ENTRIES, "4-2")  # 指定順が逆でも並び順で返す
    assert [e.index for e in got] == [2, 3, 4]


def test_range_clamped_to_existing():
    got = pick(ENTRIES, "3-99")
    assert [e.index for e in got] == [3, 4, 5]


def test_out_of_range_raises():
    with pytest.raises(ValueError):
        pick(ENTRIES, "9")


def test_garbage_raises():
    with pytest.raises(ValueError):
        pick(ENTRIES, "abc")
    with pytest.raises(ValueError):
        pick(ENTRIES, "")
