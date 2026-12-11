"""
formatter.py —— 一键整理缩进与中文标点纠偏（纯 Python 标准库）
作用：
1. 只替换位于字符串引号和注释之外的中文全角标点（保护字符串里面的中文文案不被误改）
2. 统一 Tab 为 4 个空格，清理行尾多余空白与过多连续空行
3. 检测 if/else/for/while/def/try/except 冒号后紧邻行忘缩进的情况，自动补齐 4 格
"""

import re
from checker import CHINESE_SYMBOL_MAP

BLOCK_OPEN_RE = re.compile(
    r"^(\s*)(if|elif|else|for|while|def|class|try|except|finally|with)\b.*:\s*(?:#.*)?$"
)


def _fix_chinese_symbols_outside_strings(line: str) -> tuple[str, int]:
    """仅替换单行中字符串和注释外部的中文全角标点。"""
    out = []
    in_single = False
    in_double = False
    escaped = False
    replaced = 0

    for idx, ch in enumerate(line):
        if escaped:
            out.append(ch)
            escaped = False
            continue
        if ch == "\\" and (in_single or in_double):
            out.append(ch)
            escaped = True
            continue
        if ch == "'" and not in_double:
            in_single = not in_single
            out.append(ch)
            continue
        if ch == '"' and not in_single:
            in_double = not in_double
            out.append(ch)
            continue

        if not in_single and not in_double:
            if ch == "#":
                out.append(line[idx:])
                break
            if ch in CHINESE_SYMBOL_MAP:
                expected, _ = CHINESE_SYMBOL_MAP[ch]
                out.append(expected)
                replaced += 1
                continue

        out.append(ch)

    return "".join(out), replaced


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

    cn_count = 0
    tab_lines = 0
    trail_lines = 0
    indent_fixed = 0
    blank_collapsed = 0

    pass1 = []
    for line in raw_lines:
        # 1. 清理行尾空格
        stripped_right = line.rstrip(" \t")
        if stripped_right != line:
            trail_lines += 1

        # 2. 行首 Tab 统一转为 4 空格
        leading_match = re.match(r"^[ \t]+", stripped_right)
        if leading_match and "\t" in leading_match.group(0):
            lead = leading_match.group(0).replace("\t", "    ")
            stripped_right = lead + stripped_right[len(leading_match.group(0)) :]
            tab_lines += 1

        # 3. 替换引号外中文标点
        fixed_line, count = _fix_chinese_symbols_outside_strings(stripped_right)
        cn_count += count
        pass1.append(fixed_line)

    # 4. 保守修复冒号块下一行明显忘了缩进的情况（例如 for x in a:\nprint(x)）
    pass2 = list(pass1)
    for i in range(len(pass2) - 1):
        curr = pass2[i]
        m = BLOCK_OPEN_RE.match(curr)
        if not m:
            continue
        base_indent = len(m.group(1))
        # 找到后面第一行非空且非纯注释行
        j = i + 1
        while j < len(pass2) and (not pass2[j].strip() or pass2[j].lstrip().startswith("#")):
            j += 1
        if j < len(pass2):
            nxt = pass2[j]
            nxt_indent = len(nxt) - len(nxt.lstrip(" "))
            nxt_word = nxt.lstrip(" ").split(" ", 1)[0].rstrip(":")
            # 如果下一行与当前块同级且不是 elif/else/except/finally，则补 4 空格缩进
            if nxt_indent == base_indent and nxt_word not in ("elif", "else", "except", "finally"):
                pass2[j] = (" " * (base_indent + 4)) + nxt.lstrip(" ")
                indent_fixed += 1

    # 5. 压缩 3 个及以上连续空行，保留最多 2 个空行，去除开头多余空行
    pass3 = []
    empty_run = 0
    for line in pass2:
        if line.strip() == "":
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
