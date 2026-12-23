"""欧美番号解析与无码番号识别回归测试（Batch3-A）."""

import pytest

from mdcx.number import get_file_number, get_number_letters, is_uncensored


@pytest.mark.parametrize(
    ("file_name", "expected"),
    [
        ("Brazzers.Exxtra.2024.05.01.Scene.mp4", "Brazzersexxtra.24.05.01"),
        ("Brazzers-Exxtra-2024-05-01-Scene.mp4", "Brazzersexxtra.24.05.01"),
        ("site_24_05_01.mp4", "Site.24.05.01"),
        ("SexArt.11.11.11.mp4", "Sexart.11.11.11"),
    ],
)
def test_western_file_numbers(file_name: str, expected: str):
    assert get_file_number(file_name, []) == expected


def test_western_branch_does_not_steal_japanese_codes():
    assert get_file_number("SSIS-001.mp4", []) == "SSIS-001"
    assert get_file_number("hhd800.com@SSIS-001.mp4", []) == "SSIS-001"


@pytest.mark.parametrize("file_name", ["H4610-ori696.mp4", "C0930-ki221218.mp4", "H0930-ori1665.mp4"])
def test_amateur_uncensored_codes_stay_japanese(file_name: str):
    prefix = file_name.split("-")[0].upper()
    number = get_file_number(file_name, [])
    assert number.startswith(f"{prefix}-")
    assert get_number_letters(number) == prefix
    assert is_uncensored(number) is True


def test_h4610_three_digit_tail_not_taken_by_date_branch():
    number = get_file_number("H4610-ori696.mp4", [])
    assert number == "H4610-ORI696"
    assert "." not in number  # 欧美「站点.日期」形态不应命中
    assert get_number_letters(number) == "H4610"


def test_recognized_only_signature_kept():
    assert get_file_number("totally random clip.mp4", [], recognized_only=True) == ""
    assert get_file_number("totally random clip.mp4", []) != ""
