# fontos

列出系统中已安装的字体家族。公共 API 只有两个函数，都返回排序后去重的
`list[str]`。

| 函数 | 数据来源 | 依赖 |
| --- | --- | --- |
| `fol()` | Tk 的字体家族视图 | `tkinter`（需图形会话） |
| `ffol()` | 直接解析字体文件的 `name` 表 | `fontTools`（无需图形会话） |

## 安装

```console
uv add fontos
# 或
pip install fontos
```

## 用法

```python
import fontos

for family in fontos.fol():
    print(family)

# 不依赖 Tk 的版本，可在服务器/容器中运行
families = fontos.ffol()
```

`ffol()` 的家族名优先取排版家族名（name ID 16），缺失时退回家族名
（name ID 1）；若该家族带中文本地化名称，会附加在括号里：

```python
"Microsoft YaHei (微软雅黑)"

"Source Han Sans SC (思源黑体 CN)"
```

## 说明

- `fol()` 需要可用的图形会话，无显示器的环境下会抛出 `tkinter.TclError`；
  Tk 也必须在主线程中调用。
- `ffol()` 递归扫描平台字体目录：Windows 为 `%WINDIR%\Fonts` 与用户字体目录，
  macOS 为 `/System/Library/Fonts`、`/Library/Fonts`、`~/Library/Fonts`，
  Linux 遵循 `XDG_DATA_HOME` / `XDG_DATA_DIRS`。无法解析的字体文件会被静默
  跳过，把 `fontos` 的日志级别调成 `DEBUG` 可以看到具体原因。
- 两个函数互不保证结果一致：Tk 会按字重/字宽拆分 CJK 家族，而 `ffol()` 按
  字体文件中的元数据归类。

## 开发

```console
uv sync
uv run pytest
```
