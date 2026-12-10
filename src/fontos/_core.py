"""fontos 的内部实现。

对外只公开 :func:`fol` 与 :func:`ffol`，见 :mod:`fontos`。
"""

from __future__ import annotations

import logging
import os
import sys
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Any

from fontTools.ttLib import TTCollection, TTFont

__all__ = ["ffol", "fol"]

_log = logging.getLogger(__name__)

_FONT_SUFFIXES = frozenset({".ttf", ".otf", ".ttc", ".otc"})
_COLLECTION_SUFFIXES = frozenset({".ttc", ".otc"})

# name 表 ID：家族名 / 排版家族名（后者优先，与 Win32 字体选择器一致）
_NAME_ID_FAMILY = 1
_NAME_ID_TYPOGRAPHIC_FAMILY = 16

_PLATFORM_ID_WINDOWS = 3
_LCID_PRIMARY_MASK = 0x3FF
_LCID_PRIMARY_CHINESE = 0x04  # 中文各变体（zh-CN/TW/HK/SG…）共用主语言 ID


def fol() -> list[str]:
    """返回 Tk（操作系统字体视图）报告的字体家族名，已排序并去重。

    与 :func:`ffol` 不同，这里不解析字体文件，得到的是工具包实际可用的
    家族名，例如 CJK 字体常被拆成 ``Family`` / ``Family Black`` 等多个条目。

    Tk 需要可用的图形会话，因此在无显示器的环境（如无 X11 的容器）会抛出
    :class:`tkinter.TclError`；解释器未提供 ``tkinter`` 模块时抛 :class:`ImportError`。
    Tk 的调用需在主线程中进行。

    Returns:
        按字典序排序的字体家族名列表。
    """
    import tkinter
    from tkinter import font

    root = tkinter.Tk()
    root.withdraw()
    try:
        return sorted(set(font.families(root)))
    finally:
        root.destroy()


def ffol() -> list[str]:
    """扫描系统字体文件，返回其 ``name`` 表中记录的家族名，已排序并去重。

    直接读取字体文件元数据，不依赖任何图形后端，因此可在无显示环境使用。
    家族名优先取排版家族名（ID 16），缺失时退回家族名（ID 1）；若该家族
    带有中文（Windows platform、LCID 主语言 0x04）本地化名称，会追加在
    括号内，例如 ``"Microsoft YaHei (微软雅黑)"``。

    无法解析的字体文件会被静默跳过（可用 :mod:`logging` 打开 DEBUG 日志查看原因）。

    Returns:
        按字典序排序的字体家族名列表。
    """
    families: set[str] = set()
    for path in _iter_font_paths():
        families |= _families_in(path)
    return sorted(families)


def _font_dirs() -> list[Path]:
    """返回当前平台上常规的系统/用户字体目录（可能不存在）。"""
    home = Path.home()

    if sys.platform == "win32":
        windir = Path(os.environ.get("WINDIR") or r"C:\Windows")
        local_appdata = Path(
            os.environ.get("LOCALAPPDATA") or home / "AppData" / "Local"
        )
        return [
            windir / "Fonts",
            local_appdata / "Microsoft" / "Windows" / "Fonts",
        ]

    if sys.platform == "darwin":
        return [
            Path("/System/Library/Fonts"),
            Path("/System/Library/Fonts/Supplemental"),
            Path("/Library/Fonts"),
            home / "Library" / "Fonts",
        ]

    data_home = Path(os.environ.get("XDG_DATA_HOME") or home / ".local" / "share")
    data_dirs = os.environ.get("XDG_DATA_DIRS") or "/usr/local/share:/usr/share"
    return [
        home / ".fonts",
        data_home / "fonts",
        *(Path(d) / "fonts" for d in data_dirs.split(os.pathsep) if d),
    ]


def _iter_font_paths() -> Iterator[Path]:
    """递归遍历字体目录，产出字体文件路径（按真实路径去重）。"""
    seen: set[Path] = set()
    for directory in _font_dirs():
        if not directory.is_dir():
            continue
        for root, _dirnames, filenames in os.walk(directory):
            for filename in filenames:
                path = Path(root) / filename
                if path.suffix.lower() not in _FONT_SUFFIXES:
                    continue
                if not path.is_file():  # 悬空符号链接等：并非真实字体文件
                    continue
                try:
                    key = path.resolve()
                except OSError:
                    key = path
                if key in seen:
                    continue
                seen.add(key)
                yield path


@contextmanager
def _tolerated(what: str, path: Path) -> Iterator[None]:
    """隔离畸形字体文件：字体文件是不可信输入，任何异常都不该中断整次扫描。"""
    try:
        yield
    except Exception:  # noqa: BLE001 - 见上：字体文件是不可信输入，异常类型无法穷举
        _log.debug("跳过%s: %s", what, path, exc_info=True)


def _families_in(path: Path) -> set[str]:
    """读取单个字体文件（含 TTC/OTC 集合）中的家族名。"""
    families: set[str] = set()

    if path.suffix.lower() in _COLLECTION_SUFFIXES:
        with (
            _tolerated("无法读取的字体文件", path),
            TTCollection(str(path), lazy=True) as collection,
        ):
            for font in collection.fonts:
                _add_family(font, families, path)
    else:
        with (
            _tolerated("无法读取的字体文件", path),
            TTFont(str(path), lazy=True) as font,
        ):
            _add_family(font, families, path)

    return families


def _add_family(font: TTFont, families: set[str], path: Path) -> None:
    """把 ``font`` 的家族名标签加入 ``families``，失败则跳过。"""
    with _tolerated("无法解析 name 表的字体", path):
        label = _family_label(font["name"])
        if label:
            families.add(label)


def _family_label(name_table: Any) -> str | None:
    """由 ``name`` 表构造家族名标签，例如 ``"Source Han Sans (思源黑体)"``。"""
    typographic = name_table.getDebugName(_NAME_ID_TYPOGRAPHIC_FAMILY)
    family = typographic or name_table.getDebugName(_NAME_ID_FAMILY)
    if not family:
        return None

    name_id = _NAME_ID_TYPOGRAPHIC_FAMILY if typographic else _NAME_ID_FAMILY
    localized = _chinese_names(name_table, name_id)
    localized.discard(family)
    if not localized:
        return family
    return f"{family} ({' / '.join(sorted(localized))})"


def _chinese_names(name_table: Any, name_id: int) -> set[str]:
    """收集指定 name ID 下的中文本地化名称。"""
    names: set[str] = set()
    for record in name_table.names:
        if record.nameID != name_id:
            continue
        if record.platformID != _PLATFORM_ID_WINDOWS:
            continue
        if (record.langID & _LCID_PRIMARY_MASK) != _LCID_PRIMARY_CHINESE:
            continue
        try:
            names.add(record.toUnicode())
        except (UnicodeError, LookupError):
            _log.debug("无法解码本地化名称记录: %r", record, exc_info=True)
    return names
