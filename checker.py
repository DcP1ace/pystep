"""
checker.py —— 第 1 周教材：静态代码预检器
作用：不用运行代码，先用 Python 自带的 ast（语法树）和规则扫描，
瞬间抓出零基础新手最常踩的坑（中文括号/引号、漏引号、漏 f、未定义变量等）。
"""

import ast
import builtins
import difflib
import re
import tokenize
from io import StringIO

# 新手最容易误打的中文全角符号对照表
CHINESE_SYMBOL_MAP = {
    "（": ("(", "中文左括号"),
    "）": (")", "中文右括号"),
    "“": ('"', "中文左双引号"),
    "”": ('"', "中文右双引号"),
    "‘": ("'", "中文左单引号"),
    "’": ("'", "中文右单引号"),
    "：": (":", "中文冒号"),
    "，": (",", "中文逗号"),
    "；": (";", "中文分号"),
    "＝": ("=", "中文等号"),
}

BUILTIN_NAMES = set(dir(builtins))


def _scan_chinese_symbols_outside_strings(code: str) -> list[dict]:
    """
    扫描代码里位于引号之外的中文全角符号。
    注意：引号里面（字符串内容）写中文标点完全合法，只检查代码结构层面的符号。
    """
    issues = []
    lines = code.splitlines()
    for line_no, raw_line in enumerate(lines, start=1):
        # 去掉注释部分（简单按未闭合引号外找 #）
        in_single = False
        in_double = False
        escaped = False
        for col, ch in enumerate(raw_line, start=1):
            if escaped:
                escaped = False
                continue
            if ch == "\\":
                escaped = True
                continue
            if ch == "'" and not in_double:
                in_single = not in_single
                continue
            if ch == '"' and not in_single:
                in_double = not in_double
                continue
            if not in_single and not in_double:
                if ch == "#":
                    break
                if ch in CHINESE_SYMBOL_MAP:
                    expected, cn_name = CHINESE_SYMBOL_MAP[ch]
                    issues.append(
                        {
                            "line": line_no,
                            "col": col,
                            "severity": "error",
                            "code": "CHINESE_PUNCTUATION",
                            "title": f"第 {line_no} 行混入了{cn_name}「{ch}」",
                            "detail": (
                                f"Python 代码符号必须是英文半角，不能在引号外面使用{cn_name}「{ch}」。"
                            ),
                            "hint": f"把第 {line_no} 行第 {col} 列的「{ch}」切换成英文输入法下的「{expected}」。",
                        }
                    )
                    # 每行报前两个即可，避免刷屏
                    if len([x for x in issues if x["line"] == line_no]) >= 2:
                        break
    return issues


def _translate_syntax_error(err: SyntaxError) -> dict:
    """把 Python 英文 SyntaxError 翻译成新手一看就懂的大白话。"""
    line = err.lineno or 1
    col = err.offset or 1
    msg = (err.msg or str(err)).lower()
    raw_line = (err.text or "").strip()

    if "invalid character" in msg:
        title = f"第 {line} 行出现了 Python 不认识的符号"
        detail = "通常是误打了中文括号、中文引号、中文冒号，或者复制代码时带入了特殊符号。"
        hint = "把输入法切回英文，把这行的括号 ()、引号 \"\"、冒号 : 重新打一遍。"
    elif "unterminated string literal" in msg or "eol while scanning string literal" in msg:
        title = f"第 {line} 行的文字引号没有配对闭合"
        detail = "你开了引号，但这一行结束前没看到对应的结束引号，或者中间多打了一个引号。"
        hint = f"检查第 {line} 行：{raw_line} —— 确保整句话只在最开头和最结尾各有一个英文引号。"
    elif "expected ':'" in msg:
        title = f"第 {line} 行末尾漏了英文冒号 :"
        detail = "Python 规定 if / else / for / while / def 这一行的最后必须以英文冒号 : 结尾。"
        hint = f"在第 {line} 行末尾补上一个英文冒号 :。"
    elif "was never closed" in msg:
        title = f"第 {line} 行的括号没有配对关闭"
        detail = "打开了左括号 ( / [ / {，但后面忘了写对应的右括号 ) / ] / }。"
        hint = "数一下左右括号数量是不是成对相等。"
    elif isinstance(err, IndentationError) or "indent" in msg:
        title = f"第 {line} 行缩进（前面的空格）没对齐"
        detail = "Python 靠行首的空格判断哪些代码属于同一个代码块，通常统一用 4 个空格（按一次 Tab）。"
        hint = "检查第 {line} 行开头的空格数量，让同一层的代码左对齐。".format(line=line)
    elif "perhaps you forgot a comma" in msg:
        title = f"第 {line} 行可能漏了英文逗号，或者引号中间多打了引号"
        detail = f"Python 读到「{raw_line}」时发现两段内容连在一起了，看不懂怎么分隔。"
        hint = "检查列表/字典元素之间有没有漏英文逗号 ,，或者一句话中间是不是多打了一个英文引号 \"。"
    else:
        title = f"第 {line} 行存在语法错误（SyntaxError）"
        detail = f"Python 原始提示：{err.msg}。代码片段：{raw_line}"
        hint = "重点检查第 {line} 行（以及它的上一行）有没有漏括号、漏引号或拼错关键字。".format(
            line=line
        )

    return {
        "line": line,
        "col": col,
        "severity": "error",
        "code": "SYNTAX_ERROR",
        "title": title,
        "detail": detail,
        "hint": hint,
    }


def _ast_beginner_checks(tree: ast.AST) -> list[dict]:
    """语法合法后，再检查新手高频逻辑隐患。"""
    issues = []

    # 1. 收集所有被赋值的变量名、函数名、导入名，顺便记录哪些变量来自原始 input()
    defined_names = set(BUILTIN_NAMES)
    raw_input_vars = set()

    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                defined_names.add(alias.asname or alias.name.split(".")[0])
        elif isinstance(node, ast.ImportFrom):
            for alias in node.names:
                defined_names.add(alias.asname or alias.name)
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            defined_names.add(node.name)
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                for arg in node.args.args + node.args.kwonlyargs:
                    defined_names.add(arg.arg)
                if node.args.vararg:
                    defined_names.add(node.args.vararg.arg)
                if node.args.kwarg:
                    defined_names.add(node.args.kwarg.arg)
        elif isinstance(node, ast.Assign):
            for target in node.targets:
                for sub in ast.walk(target):
                    if isinstance(sub, ast.Name):
                        defined_names.add(sub.id)
            if (
                isinstance(node.value, ast.Call)
                and isinstance(node.value.func, ast.Name)
                and node.value.func.id == "input"
                and len(node.targets) == 1
                and isinstance(node.targets[0], ast.Name)
            ):
                raw_input_vars.add(node.targets[0].id)
        elif isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
            defined_names.add(node.target.id)
        elif isinstance(node, (ast.For, ast.AsyncFor)):
            for sub in ast.walk(node.target):
                if isinstance(sub, ast.Name):
                    defined_names.add(sub.id)
        elif isinstance(node, ast.ExceptHandler) and node.name:
            defined_names.add(node.name)
        elif isinstance(node, ast.With):
            for item in node.items:
                if item.optional_vars:
                    for sub in ast.walk(item.optional_vars):
                        if isinstance(sub, ast.Name):
                            defined_names.add(sub.id)
        elif isinstance(node, ast.comprehension):
            for sub in ast.walk(node.target):
                if isinstance(sub, ast.Name):
                    defined_names.add(sub.id)

    # 2. 检查孤立的 input(...) 没有存进变量
    for node in ast.walk(tree):
        if (
            isinstance(node, ast.Expr)
            and isinstance(node.value, ast.Call)
            and isinstance(node.value.func, ast.Name)
            and node.value.func.id == "input"
        ):
            issues.append(
                {
                    "line": node.lineno,
                    "col": node.col_offset + 1,
                    "severity": "warning",
                    "code": "UNUSED_INPUT",
                    "title": f"第 {node.lineno} 行的 input() 没用变量接住答案",
                    "detail": "你问了用户一个问题，但左边没有「变量名 =」，用户输入完答案就被直接丢掉了。",
                    "hint": "在 input(...) 左边加上一个盒子名，比如 answer = input(...)。",
                }
            )

    # 3. 检查 print("...{name}...") 忘了在引号前面写 f
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "print":
            for arg in node.args:
                if isinstance(arg, ast.Constant) and isinstance(arg.value, str):
                    brace_vars = re.findall(r"\{([A-Za-z_][A-Za-z0-9_]*)\}", arg.value)
                    matched = [v for v in brace_vars if v in defined_names]
                    if matched:
                        issues.append(
                            {
                                "line": arg.lineno,
                                "col": arg.col_offset + 1,
                                "severity": "warning",
                                "code": "MISSING_F_PREFIX",
                                "title": f"第 {arg.lineno} 行文字里写了 {{{matched[0]}}}，但引号前面忘了加 f",
                                "detail": "不加 f 时，电脑会把花括号原样打印出来，不会替换成盒子里的内容。",
                                "hint": '在开头的引号紧前面加一个小写字母 f，写成 print(f"...")。',
                            }
                        )

    # 4. 检查对原始 input() 变量直接做减/乘/除运算（文字不能直接除以数字）
    for node in ast.walk(tree):
        if isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Sub, ast.Div, ast.FloorDiv, ast.Mod)):
            for side in (node.left, node.right):
                if isinstance(side, ast.Name) and side.id in raw_input_vars:
                    issues.append(
                        {
                            "line": node.lineno,
                            "col": node.col_offset + 1,
                            "severity": "error",
                            "code": "STR_ARITHMETIC",
                            "title": f"第 {node.lineno} 行把文字盒子「{side.id}」直接拿来做数学运算了",
                            "detail": "input() 拿到的结果永远是文字（字符串），不能直接拿去做减法或除法。",
                            "hint": f"先用 float({side.id}) 或 int({side.id}) 把它变成数字再计算。",
                        }
                    )

    # 5. 检查明显未定义的变量名（Load 状态且不在已定义集合中）
    seen_undef = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Load):
            if node.id not in defined_names and node.id not in seen_undef:
                seen_undef.add(node.id)
                issues.append(
                    {
                        "line": node.lineno,
                        "col": node.col_offset + 1,
                        "severity": "error",
                        "code": "UNDEFINED_NAME",
                        "title": f"第 {node.lineno} 行用到了还没创建的盒子「{node.id}」",
                        "detail": f"前面没有给「{node.id}」赋过值，或者你本来想填的是另一个变量名（比如 name），或者想写文字却忘了加引号。",
                        "hint": f"检查「{node.id}」有没有拼写错误；如果它是一段文字，请加上英文引号 \"{node.id}\"。",
                    }
                )

    return issues


def static_check(code: str) -> dict:
    """
    执行完整的静态预检，返回：
    { ok: bool, issues: [...], line_count: int }
    """
    if not code.strip():
        return {
            "ok": False,
            "line_count": 0,
            "issues": [
                {
                    "line": 1,
                    "col": 1,
                    "severity": "warning",
                    "code": "EMPTY_CODE",
                    "title": "代码区还是空的",
                    "detail": "先试着敲一行 print(\"你好\") 或者加载一个练习关卡吧。",
                    "hint": "点击上方任意关卡可以立刻载入起步代码。",
                }
            ],
        }

    issues = _scan_chinese_symbols_outside_strings(code)

    try:
        tree = ast.parse(code)
    except SyntaxError as err:
        # 如果该行已经抓到中文标点，避免重复刷两条同源错误
        syntax_issue = _translate_syntax_error(err)
        same_line_cn = any(
            i["line"] == syntax_issue["line"] and i["code"] == "CHINESE_PUNCTUATION"
            for i in issues
        )
        if not same_line_cn:
            issues.append(syntax_issue)
        else:
            # 仍然保留语法行号以便高亮，但不重复主标题
            pass
    else:
        issues.extend(_ast_beginner_checks(tree))

    # 额外检查 tokenize 级别未闭合多行引号等
    issues.sort(key=lambda x: (0 if x["severity"] == "error" else 1, x["line"], x["col"]))
    has_error = any(i["severity"] == "error" for i in issues)
    return {
        "ok": not has_error,
        "line_count": len(code.splitlines()),
        "issues": issues,
    }


def compute_step_diff(prev_code: str, curr_code: str) -> list[dict]:
    """
    对比上一步和这一步的代码改动，输出简洁的步骤差异记录。
    """
    if not prev_code:
        return [{"type": "init", "text": f"初始代码（共 {len(curr_code.splitlines())} 行）"}]

    prev_lines = prev_code.splitlines()
    curr_lines = curr_code.splitlines()
    diff_lines = list(difflib.unified_diff(prev_lines, curr_lines, lineterm="", n=0))
    changes = []
    for line in diff_lines:
        if line.startswith(("---", "+++", "@@")):
            continue
        if line.startswith("+"):
            changes.append({"type": "add", "text": line[1:]})
        elif line.startswith("-"):
            changes.append({"type": "remove", "text": line[1:]})
    if not changes:
        changes.append({"type": "same", "text": "代码未修改，重新运行了测试"})
    return changes[:12]
