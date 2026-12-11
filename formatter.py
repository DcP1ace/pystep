"""
formatter.py —— 一键整理缩进与中文标点纠偏（纯 Python 标准库）
作用：
1. 只替换位于字符串引号和注释之外的中文全角标点（保护字符串里面的中文文案不被误改）
2. 统一 Tab 为 4 个空格，清理行尾多余空白与过多连续空行
3. 检测 if/else/for/while/def/try/except 冒号后紧邻行忘缩进的情况，自动补齐 4 格
"""

import ast
import re
from checker import CHINESE_SYMBOL_MAP, protected_source_ranges, unprotected_columns

BLOCK_OPEN_RE = re.compile(
    r"^(\s*)(if|elif|else|for|while|def|class|try|except|finally|with)\b.*:\s*(?:#.*)?$"
)


def _syntax_tree(code: str) -> str | None:
    try:
        return ast.dump(ast.parse(code))
    except (SyntaxError, ValueError):
        return None


def format_python_code(code: str) -> dict:
    """
    安全整理新手 Python 代码，返回：
    {
      "changed": bool,
      "code": str,
      "changes": list[str],
      "summary": str
    }
    """
    if not code:
        return {"changed": False, "code": "", "changes": [], "summary": "代码区为空，无需整理。"}

    raw_lines = code.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    protected, preserve_lines = protected_source_ranges(raw_lines)
    original_tree = _syntax_tree(code)

    cn_count = 0
    tab_lines = 0
    trail_lines = 0
    indent_fixed = 0
    blank_collapsed = 0

    pass1 = []
    for row, line in enumerate(raw_lines, start=1):
        if row in preserve_lines:
            pass1.append(line)
            continue
        characters = list(line)
        for column in unprotected_columns(line, protected.get(row, [])):
            if line[column] in CHINESE_SYMBOL_MAP:
                characters[column] = CHINESE_SYMBOL_MAP[line[column]][0]
                cn_count += 1

        # 1. 清理行尾空格
        stripped_right = "".join(characters).rstrip(" \t")
        if len(stripped_right) != len(line):
            trail_lines += 1

        # 2. 行首 Tab 统一转为 4 空格
        leading_match = re.match(r"^[ \t]+", stripped_right)
        if leading_match and "\t" in leading_match.group(0):
            lead = leading_match.group(0).replace("\t", "    ")
            stripped_right = lead + stripped_right[len(leading_match.group(0)) :]
            tab_lines += 1

        pass1.append(stripped_right)

    # 4. 保守修复冒号块下一行明显忘了缩进的情况（例如 for x in a:\nprint(x)）
    pass2 = list(pass1)
    if original_tree is None and _syntax_tree("\n".join(pass1)) is None:
        for i, line in enumerate(pass2):
            m = BLOCK_OPEN_RE.match(line)
            if not m or i + 1 in preserve_lines:
                continue
            base_indent = len(m.group(1))
            j = i + 1
            while j < len(pass2) and (not pass2[j].strip() or pass2[j].lstrip().startswith("#")):
                j += 1
            if j < len(pass2) and j + 1 not in preserve_lines:
                nxt = pass2[j]
                nxt_indent = len(nxt) - len(nxt.lstrip(" "))
                nxt_word = nxt.lstrip(" ").split(" ", 1)[0].rstrip(":")
                if nxt_indent == base_indent and nxt_word not in ("elif", "else", "except", "finally"):
                    pass2[j] = (" " * (base_indent + 4)) + nxt.lstrip(" ")
                    indent_fixed += 1

    # 5. 压缩 3 个及以上连续空行，保留最多 2 个空行，去除开头多余空行
    pass3 = []
    empty_run = 0
    for row, line in enumerate(pass2, start=1):
        if row not in preserve_lines and line.strip() == "":
            empty_run += 1
            if empty_run <= 2:
                pass3.append("")
            else:
                blank_collapsed += 1
        else:
            empty_run = 0
            pass3.append(line)

    # 统一末尾保留单个换行
    while len(pass3) > 1 and pass3[-1] == "":
        pass3.pop()
    formatted = "\n".join(pass3) + ("\n" if pass3 and any(ln.strip() for ln in pass3) else "")
    if original_tree is not None and _syntax_tree(formatted) != original_tree:
        return {"changed": False, "code": code, "changes": [], "summary": "自动整理可能改变代码含义，已保留原代码。"}

    changes = []
    if cn_count:
        changes.append(f"替换 {cn_count} 处引号外中文标点")
    if tab_lines:
        changes.append(f"将 {tab_lines} 行 Tab 转为 4 空格")
    if indent_fixed:
        changes.append(f"补齐 {indent_fixed} 处冒号后缩进")
    if trail_lines:
        changes.append(f"清理 {trail_lines} 行末尾空白")
    if blank_collapsed:
        changes.append(f"合并 {blank_collapsed} 行多余空行")

    changed = formatted != code
    if not changes and changed:
        changes.append("规范化换行符")

    summary = "已整理：" + "、".join(changes) if changes else "代码格式已整齐，无需调整。"
    return {
        "changed": changed,
        "code": formatted,
        "changes": changes,
        "summary": summary,
    }
