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


def protected_source_ranges(lines: list[str]) -> tuple[dict[int, list[tuple[int, int]]], set[int]]:
    """Identify strings and comments so punctuation repair only touches Python syntax."""
    ranges: dict[int, list[tuple[int, int]]] = {}
    preserve_lines: set[int] = set()
    interpolated_starts: list[tuple[int, int]] = []

    def protect(start: tuple[int, int], end: tuple[int, int]) -> None:
        for row in range(start[0], min(end[0], len(lines)) + 1):
            left = start[1] if row == start[0] else 0
            right = end[1] if row == end[0] else len(lines[row - 1])
            ranges.setdefault(row, []).append((left, right))
            if start[0] != end[0]:
                preserve_lines.add(row)

    try:
        for token in tokenize.generate_tokens(StringIO("\n".join(lines)).readline):
            kind = tokenize.tok_name[token.type]
            if kind in ("FSTRING_START", "TSTRING_START"):
                interpolated_starts.append(token.start)
            elif kind in ("FSTRING_END", "TSTRING_END") and interpolated_starts:
                protect(interpolated_starts.pop(), token.end)
            elif kind in ("STRING", "COMMENT"):
                protect(token.start, token.end)
            elif kind == "ERRORTOKEN" and token.string in ("'", '"'):
                row = token.start[0]
                protect(token.start, (row, len(lines[row - 1])))
    except (tokenize.TokenError, IndentationError) as exc:
        start = exc.args[1] if isinstance(exc, tokenize.TokenError) else (exc.lineno or 1, 0)
        if interpolated_starts:
            start = min(start, interpolated_starts[0])
        protect(start, (len(lines), len(lines[-1])))
        preserve_lines.update(range(start[0], len(lines) + 1))
    return ranges, preserve_lines


def unprotected_columns(line: str, spans: list[tuple[int, int]]):
    position = 0
    for start, end in sorted(spans):
        yield from range(position, start)
        position = max(position, end)
    yield from range(position, len(line))


def _scan_chinese_symbols_outside_strings(code: str) -> list[dict]:
    issues = []
    lines = code.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    ranges, _ = protected_source_ranges(lines)
    for row, line in enumerate(lines, start=1):
        count = 0
        for column in unprotected_columns(line, ranges.get(row, [])):
            ch = line[column]
            if ch not in CHINESE_SYMBOL_MAP:
                continue
            expected, name = CHINESE_SYMBOL_MAP[ch]
            issues.append({
                "line": row, "col": column + 1, "severity": "error", "code": "CHINESE_PUNCTUATION",
                "title": f"第 {row} 行混入了{name}「{ch}」",
                "detail": f"Python 代码符号必须使用半角字符，不能在引号外使用{name}。",
                "hint": f"把第 {row} 行第 {column + 1} 列的「{ch}」改成「{expected}」。",
            })
            count += 1
            if count == 2:
                break
    return issues


def _translate_syntax_error(err: SyntaxError) -> dict:
    """把 Python 英文 SyntaxError 翻译成新手一看就懂的大白话。"""
    line = err.lineno or 1
    col = err.offset or 1
    msg = (err.msg or str(err)).lower()
    raw_line = (err.text or "").strip()

    if "maybe you meant '=='" in msg or (
        ("cannot assign" in msg or "invalid syntax" in msg)
        and re.match(r"^(?:if|elif|while)\b.*[^=!<>]=(?!=)", raw_line)
    ):
        return {
            "line": line,
            "col": col,
            "severity": "error",
            "code": "ASSIGN_IN_CONDITION",
            "title": f"第 {line} 行条件判断里把「==」误写成了「=」",
            "detail": "单个等号 = 表示「把右边存进左边盒子」，判断两边是否相等必须用两个等号 ==。",
            "hint": f"检查第 {line} 行：{raw_line} —— 把条件里的 = 改成 ==。",
        }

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

    # 1. 收集所有被赋值的变量名、函数名、导入名
    defined_names = set(BUILTIN_NAMES)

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
                for arg in node.args.posonlyargs + node.args.args + node.args.kwonlyargs:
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

    issues.extend(_input_arithmetic_checks(tree))
    issues.extend(_missing_return_checks(tree))
    issues.extend(_shadow_builtin_checks(tree))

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


def _input_arithmetic_checks(tree: ast.AST) -> list[dict]:
    issues = []
    for node in ast.walk(tree):
        for _, block in ast.iter_fields(node):
            if not isinstance(block, list) or not block or not isinstance(block[0], ast.stmt):
                continue
            raw_inputs: set[str] = set()
            for statement in block:
                for expression in ast.iter_child_nodes(statement):
                    if not isinstance(expression, ast.expr):
                        continue
                    for item in ast.walk(expression):
                        if not isinstance(item, ast.BinOp) or not isinstance(item.op, (ast.Sub, ast.Div, ast.FloorDiv)):
                            continue
                        for operand in (item.left, item.right):
                            if isinstance(operand, ast.Name) and operand.id in raw_inputs:
                                issues.append({
                                    "line": item.lineno, "col": item.col_offset + 1, "severity": "warning",
                                    "code": "STR_ARITHMETIC",
                                    "title": f"第 {item.lineno} 行可能在对 input() 返回的字符串做数学运算",
                                    "detail": f"「{operand.id}」最近一次直接接收了 input() 返回的文本。",
                                    "hint": f"如果这里要计算数字，先用 float({operand.id}) 或 int({operand.id}) 转换。",
                                })
                if not isinstance(statement, (ast.Assign, ast.AnnAssign, ast.AugAssign, ast.Expr)):
                    raw_inputs.clear()
                    continue
                raw_inputs.difference_update(
                    item.id for item in ast.walk(statement)
                    if isinstance(item, ast.Name) and isinstance(item.ctx, ast.Store)
                )
                if (
                    isinstance(statement, ast.Assign) and isinstance(statement.value, ast.Call)
                    and isinstance(statement.value.func, ast.Name) and statement.value.func.id == "input"
                ):
                    raw_inputs.update(target.id for target in statement.targets if isinstance(target, ast.Name))
    return issues


RISKY_SHADOW_BUILTINS = frozenset(
    {"list", "dict", "str", "int", "float", "input", "print", "len", "sum", "range", "open"}
)


def _missing_return_checks(tree: ast.AST) -> list[dict]:
    """提醒新手：定义了函数并把调用结果赋值给变量或 print，但函数里忘了写 return。"""
    no_return_funcs: dict[str, int] = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef):
            has_value_return = any(
                isinstance(sub, ast.Return) and sub.value is not None
                for sub in ast.walk(node)
            )
            if not has_value_return:
                no_return_funcs[node.name] = node.lineno

    if not no_return_funcs:
        return []

    used_call_names: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, (ast.Assign, ast.AnnAssign, ast.Return)):
            val = node.value
            if val is not None:
                for sub in ast.walk(val):
                    if isinstance(sub, ast.Call) and isinstance(sub.func, ast.Name):
                        used_call_names.add(sub.func.id)
        elif isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "print":
            for arg in node.args:
                for sub in ast.walk(arg):
                    if isinstance(sub, ast.Call) and isinstance(sub.func, ast.Name):
                        used_call_names.add(sub.func.id)

    issues = []
    for fname, lineno in no_return_funcs.items():
        if fname in used_call_names:
            issues.append(
                {
                    "line": lineno,
                    "col": 1,
                    "severity": "warning",
                    "code": "MISSING_RETURN",
                    "title": f"第 {lineno} 行的函数「{fname}」没有写 return，调用结果会变成 None",
                    "detail": f"你在外面用变量接住了 {fname}(...) 的结果或直接打印了它，但函数体里没有 return 把结果交出来。",
                    "hint": f"在函数 {fname} 末尾加上 return 结果变量。",
                }
            )
    return issues


def _shadow_builtin_checks(tree: ast.AST) -> list[dict]:
    """提醒新手不要把变量起名成 list / str / dict / input 等内置函数名。"""
    issues = []
    seen: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Assign):
            for target in node.targets:
                for sub in ast.walk(target):
                    if isinstance(sub, ast.Name) and sub.id in RISKY_SHADOW_BUILTINS and sub.id not in seen:
                        seen.add(sub.id)
                        issues.append(
                            {
                                "line": sub.lineno,
                                "col": sub.col_offset + 1,
                                "severity": "warning",
                                "code": "SHADOW_BUILTIN",
                                "title": f"第 {sub.lineno} 行用内置名称「{sub.id}」当变量名了",
                                "detail": f"「{sub.id}」是 Python 自带功能名，覆盖后后面再调用 {sub.id}(...) 会直接报 TypeError。",
                                "hint": f"把变量名改成更有业务含义的名字（例如 my_{sub.id} 或 items / text）。",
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
