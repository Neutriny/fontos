from __future__ import annotations

try:  # 部分精简发行版不带 tkinter，缺失时 fol 相关测试跳过而不是整模块收集失败
    import tkinter
except ImportError:  # pragma: no cover - 取决于运行环境
    tkinter = None  # type: ignore[assignment]

import pytest

import fontos
from fontos._core import _family_label, _font_dirs, _iter_font_paths


class _Record:
    def __init__(
        self, name_id: int, value: str, platform_id: int = 3, lang_id: int = 0x0409
    ):
        self.nameID = name_id
        self.platformID = platform_id
        self.langID = lang_id
        self._value = value

    def toUnicode(self) -> str:
        return self._value

    def __repr__(self) -> str:  # pragma: no cover - 仅调试用
        return f"_Record({self.nameID}, {self._value!r})"


class _NameTable:
    def __init__(self, records: list[_Record], *representatives: _Record):
        self.names = records
        self._representatives = {r.nameID: r for r in representatives}

    def getDebugName(self, name_id: int) -> str | None:
        record = self._representatives.get(name_id)
        return None if record is None else record.toUnicode()


def test_family_label_prefers_typographic_name_with_chinese() -> None:
    table = _NameTable(
        [
            _Record(1, "Source Han Sans SC"),
            _Record(16, "Source Han Sans SC", lang_id=0x0804),
            _Record(16, "思源黑体 CN", lang_id=0x0804),
            _Record(16, "思源黑体 CN", lang_id=0x0404),
            _Record(16, "源ノ角ゴシック", lang_id=0x0411),
            _Record(16, "Source Han Sans", platform_id=0, lang_id=0x0804),
        ],
        _Record(16, "Source Han Sans SC"),
    )

    assert _family_label(table) == "Source Han Sans SC (思源黑体 CN)"


def test_family_label_without_chinese_is_plain() -> None:
    table = _NameTable([_Record(1, "DejaVu Sans")], _Record(1, "DejaVu Sans"))

    assert _family_label(table) == "DejaVu Sans"


def test_family_label_returns_none_when_family_missing() -> None:
    assert _family_label(_NameTable([_Record(2, "Bold")])) is None


def test_font_dirs_are_absolute() -> None:
    directories = _font_dirs()

    assert directories
    assert all(directory.is_absolute() for directory in directories)


def test_iter_font_paths_yields_real_font_files() -> None:
    paths = list(_iter_font_paths())

    assert paths, "预期在当前平台上至少找到一个字体文件"
    assert all(p.is_file() for p in paths)
    assert len(paths) == len(set(paths))


def test_ffol_returns_sorted_unique_families() -> None:
    families = fontos.ffol()

    assert families
    assert families == sorted(families)
    assert len(families) == len(set(families))
    assert all(isinstance(name, str) and name for name in families)


def test_fol_returns_sorted_unique_families() -> None:
    if tkinter is None:
        pytest.skip("tkinter 不可用")

    try:
        families = fontos.fol()
    except (tkinter.TclError, ImportError) as exc:  # 无图形会话（headless CI）/ 缺 Tk
        pytest.skip(f"Tk 不可用: {exc}")

    assert families
    assert families == sorted(families)
    assert len(families) == len(set(families))


def test_public_api_is_two_functions() -> None:
    assert fontos.__all__ == ["ffol", "fol"]
