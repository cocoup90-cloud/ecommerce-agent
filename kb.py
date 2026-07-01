"""产品知识库：自动读取 data/ 目录下的第一个 xlsx 文件。
列名支持灵活识别（含"名称"/"name" 等关键词即可），详见 data/说明.md。
"""
from pathlib import Path
import config

_rows: list[dict] | None = None
_col_map: dict | None = None   # 列名映射

COL_ALIASES = {
    "name":   ["产品名称", "名称", "产品", "商品名称", "name"],
    "type":   ["产品类型", "类型", "品类", "type", "category"],
    "style":  ["风格", "style"],
    "finish": ["饰面材质", "材质", "面料", "finish", "material"],
    "params": ["参数原文", "参数", "规格", "描述", "specs", "params", "description"],
}


def _find_xlsx() -> Path | None:
    if not config.DATA_DIR.exists():
        return None
    for f in sorted(config.DATA_DIR.glob("*.xlsx")):
        return f
    return None


def _match_col(headers: list[str], key: str) -> int | None:
    """返回 headers 中与 key 对应别名匹配的列索引。"""
    aliases = [a.lower() for a in COL_ALIASES.get(key, [])]
    for i, h in enumerate(headers):
        if h.lower().strip() in aliases:
            return i
    return None


def _load() -> tuple[list[dict], dict]:
    xlsx = _find_xlsx()
    if not xlsx:
        return [], {}
    try:
        import openpyxl
        wb = openpyxl.load_workbook(xlsx, read_only=True, data_only=True)
        ws = wb.active
        all_rows = list(ws.iter_rows(values_only=True))
        if not all_rows:
            return [], {}
        headers = [str(c or "").strip() for c in all_rows[0]]
        col = {k: _match_col(headers, k) for k in COL_ALIASES}
        if col["name"] is None:
            return [], {}   # 找不到产品名称列，无法解析
        rows = []
        for row in all_rows[1:]:
            name = str(row[col["name"]] or "").strip() if col["name"] is not None else ""
            if not name:
                continue
            def get(k):
                i = col.get(k)
                return str(row[i] or "").strip() if i is not None and i < len(row) else ""
            rows.append({
                "name": name,
                "type": get("type"),
                "style": get("style"),
                "finish": get("finish"),
                "params": get("params"),
            })
        return rows, col
    except Exception:
        return [], {}


def _get() -> list[dict]:
    global _rows, _col_map
    if _rows is None:
        _rows, _col_map = _load()
    return _rows


def is_available() -> bool:
    return len(_get()) > 0


def count() -> int:
    return len(_get())


# ── 品类关键词（通用家具/家居电商，可根据行业调整）──────────────────────────────

_CATEGORY_WORDS = [
    "餐边柜", "边柜", "边几", "茶几", "餐桌", "书桌", "岛台",
    "沙发", "餐椅", "床头柜", "衣柜", "斗柜", "梳妆台",
    "置物架", "收纳柜", "玄关柜", "展示柜", "书柜", "床架",
]

_INTENT_WORDS = [
    "查一下", "查查", "查看", "列出", "有哪些", "哪款",
    "现有", "已有", "现成", "参考", "产品目录", "选品",
    "推荐款", "尺寸", "规格", "参数", "宽度", "深度", "高度",
]


def needs_kb(query: str) -> bool:
    if not is_available():
        return False
    if any(t in query for t in _INTENT_WORDS):
        return True
    if any(kw in query for kw in _CATEGORY_WORDS):
        return True
    return any(r["name"] in query for r in _get())


def _format_row(row: dict, max_params: int = 400) -> str:
    parts = [f"【{row['name']}】"]
    if row["type"]:
        parts.append(f"类型：{row['type']}")
    if row["style"]:
        parts.append(f"风格：{row['style']}")
    if row["finish"]:
        parts.append(f"材质：{row['finish']}")
    header = "  ".join(parts)
    if row["params"]:
        params = "\n".join(l for l in row["params"].split("\n") if l.strip())
        return f"{header}\n参数：\n{params[:max_params]}"
    return header


def _extract_kws(query: str) -> list[str]:
    found = [w for w in _CATEGORY_WORDS if w in query]
    if not found:
        rows = _get()
        for r in rows:
            for n in range(2, 5):
                for i in range(len(r["name"]) - n + 1):
                    part = r["name"][i:i+n]
                    if part in query and part not in found:
                        found.append(part)
    return found


def search(query: str) -> str:
    rows = _get()
    if not rows:
        return "（未配置产品数据库）"

    # 1. 精确名称匹配
    exact = [r for r in rows if r["name"] in query or query in r["name"]]
    if exact:
        return "\n\n".join(_format_row(r) for r in exact[:5])

    kws = _extract_kws(query)

    # 2. 品类关键词匹配 → 返回该品类全部
    if kws:
        cat_match = [r for r in rows if any(kw in r["name"] for kw in kws)]
        if cat_match:
            header = f"现有「{'、'.join(kws)}」共 {len(cat_match)} 款："
            items = "\n\n".join(_format_row(r, 300) for r in cat_match)
            return f"{header}\n\n{items}"

    # 3. 通用类型匹配
    if kws:
        type_map = {"柜": ["柜"], "几": ["几"], "桌": ["桌", "台"],
                    "椅": ["椅", "凳"], "床": ["床"], "沙发": ["沙发"]}
        type_kws = [t for kw in kws for t, vs in type_map.items() if any(v in kw for v in vs)]
        if type_kws:
            type_match = [r for r in rows if any(kw in r["name"] for kw in type_kws)]
            if type_match:
                header = f"现有含「{'、'.join(type_kws)}」品类共 {len(type_match)} 款："
                items = "\n\n".join(_format_row(r, 300) for r in type_match)
                return f"{header}\n\n{items}"

    # 4. 返回目录
    return get_catalog()


def get_catalog() -> str:
    rows = _get()
    if not rows:
        return "（未配置产品数据库）"
    lines = [f"产品目录（共 {len(rows)} 款）："]
    for r in rows:
        t = f"  [{r['type']}]" if r["type"] else ""
        lines.append(f"- {r['name']}{t}")
    return "\n".join(lines)
