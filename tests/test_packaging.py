"""校验打包元数据本身是否能被 PyPI 接受。

PyPI 上传时会硬性拒绝两件事，而 ``twine check`` 都不会提前发现：

* 不在 Trove 官方列表里的 classifier（400 Bad Request）；
* 不符合仓库项目名规则的 ``name``。

放在测试里跑，是为了让 ``lint`` job 在上传前就拦住，而不是等到发版才失败。
"""

from __future__ import annotations

import re
import tomllib
from pathlib import Path
from typing import Any

from trove_classifiers import classifiers as VALID_CLASSIFIERS

PYPROJECT = Path(__file__).resolve().parent.parent / "pyproject.toml"

# 与 warehouse 的 PROJECT_NAME_RE 等价（忽略大小写、仅 ASCII）
PROJECT_NAME_RE = re.compile(
    r"^([A-Z0-9]|[A-Z0-9][A-Z0-9._-]*[A-Z0-9])\Z", re.IGNORECASE | re.ASCII
)


def _project() -> dict[str, Any]:
    project: dict[str, Any] = tomllib.loads(PYPROJECT.read_text(encoding="utf-8"))[
        "project"
    ]
    return project


def test_classifiers_are_known_to_pypi() -> None:
    unknown = [c for c in _project()["classifiers"] if c not in VALID_CLASSIFIERS]

    assert not unknown, f"PyPI 会以 400 拒绝这些 classifier: {unknown}"


def test_project_name_is_acceptable_to_pypi() -> None:
    name = _project()["name"]

    assert isinstance(name, str)
    assert PROJECT_NAME_RE.match(name), f"{name!r} 不符合 PyPI 的项目名规则"
