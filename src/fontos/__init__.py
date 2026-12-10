"""fontos —— 列出系统中已安装的字体家族。

整个公共 API 只有两个函数，都返回**排序后去重的家族名列表**：

``fol()``
    通过 Tk（操作系统/工具包的字体视图）列出家族名。

``ffol()``
    直接解析系统字体文件的 ``name`` 表列出家族名，不依赖图形后端。

示例::

    >>> import fontos
    >>> families = fontos.ffol()
    >>> "Microsoft YaHei (微软雅黑)" in families
    True
"""

from __future__ import annotations

from ._core import ffol, fol

__all__ = ["ffol", "fol"]
__version__ = "0.1.0"
