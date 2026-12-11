"""
lessons.py —— 零基础到 AI 沙盒开发：12 级零断层实战阶梯（L1 -> L12）+ 自由实验室
设计原则：
1. 每关只引入 1 个核心新积木，严禁一口气堆叠多层新概念
2. 每关 starter_code 都是必须亲手补全/修错的练习，绝不「点运行直接过关」
3. 每关配套 30 秒语法小抄（cheatsheet）、正向+反向双判题条件、标准参考代码和离线巩固测验
"""

LESSONS = [
    {
        "id": "L01_vars",
        "level": "L1",
        "day": "L1 · 第 1 周",
        "new_concept": "变量与 f-string",
        "title": "变量赋值与格式化输出",
        "goal": "给 name 赋值「超弟」、days 赋值 30，并用 print(f\"...\") 打印包含两者的信息。",
        "tips": "等号 = 表示把右边的值存进左边变量；引号前加小写 f，花括号 {变量名} 才会被替换。",
        "cheatsheet": (
            'city = "上海"          # 字符串用英文双引号\n'
            'age = 18               # 数字不加引号\n'
            'print(f"{city}，{age}岁")'
        ),
        "starter_code": (
            '# 补全下面 3 处 TODO，输出应包含「超弟」和「30」\n'
            '# TODO 1：把 "超弟" 赋值给 name\n'
            'name = ""\n'
            '\n'
            '# TODO 2：把数字 30 赋值给 days\n'
            'days = 0\n'
            '\n'
            '# TODO 3：让花括号里的变量生效\n'
            'print("姓名：{name}，计划周期：{days} 天")\n'
        ),
        "reference_code": (
            'name = "超弟"\n'
            'days = 30\n'
            'print(f"姓名：{name}，计划周期：{days} 天")\n'
        ),
        "default_stdin": "",
        "expected_substrings": ["超弟", "30"],
        "forbidden_substrings": ["{name}", "{days}"],
        "criteria_hint": "输出里要真正显示「超弟」和「30」，不能把 {name} 或 {days} 原样打出来。",
        "fallback_quiz": {
            "summary": "巩固 L1：变量赋值规则、文字与数字区别、f-string 写法。",
            "mcq": [
                {
                    "id": "q1",
                    "question": '已经写了 name = "超弟"，运行 print("你好，{name}") 会输出什么？',
                    "options": ["你好，超弟", "你好，{name}", "报错 SyntaxError", "什么也不输出"],
                    "answer_index": 1,
                    "explanation": "引号前面没加 f 时，Python 会把 {name} 当成普通文字原样打印出来。",
                },
                {
                    "id": "q2",
                    "question": "下面哪句给变量赋值是完全正确的？",
                    "options": ['name == "超弟"', 'name = 超弟', 'name = "超弟"', '"超弟" = name'],
                    "answer_index": 2,
                    "explanation": "赋值是「变量名 = 值」，文字内容必须包在英文引号里。",
                },
            ],
            "coding_challenge": {
                "title": "小实战：打印工具卡片",
                "prompt": "补全 tool 变量为 \"Python\"，并在 print 引号前加上 f，让输出包含「我在学 Python」。",
                "starter_code": (
                    'tool = ""\n'
                    'print("我在学 {tool}")\n'
                ),
                "test_stdin": "",
                "expected_substrings": ["我在学 Python"],
                "forbidden_substrings": ["{tool}"],
                "hint": '把 tool 改成 "Python"，并把 print("...") 改成 print(f"...")。',
            },
        },
    },
    {
        "id": "L02_input",
        "level": "L2",
        "day": "L2 · 第 1 周",
        "new_concept": "input() 与英文标点",
        "title": "读取输入与标点纠错",
        "goal": "修正中文括号并补上变量赋值，读取「超弟」和「记账本」并打印。",
        "tips": "引号外的括号、引号、等号必须使用英文半角；input() 左侧需要「变量名 =」保存输入内容。",
        "cheatsheet": (
            'user = input("称呼：")       # 英文括号 () 和英文引号 ""\n'
            'print(f"当前用户：{user}")'
        ),
        "starter_code": (
            '# 修正下面 2 处问题：\n'
            '# 1. 把中文全角括号换成英文括号\n'
            'name = input（"称呼："）\n'
            '\n'
            '# 2. 把输入内容保存到变量 project\n'
            'input("想做的项目：")\n'
            '\n'
            'print(f"用户：{name}，项目：{project}")\n'
        ),
        "reference_code": (
            'name = input("称呼：")\n'
            'project = input("想做的项目：")\n'
            'print(f"用户：{name}，项目：{project}")\n'
        ),
        "default_stdin": "超弟\n记账本",
        "expected_substrings": ["超弟", "记账本"],
        "forbidden_substrings": ["{name}", "{project}"],
        "additional_tests": [
            {
                "name": "另一组称呼和项目", "stdin": "小林\n读书笔记",
                "expected_substrings": ["小林", "读书笔记"],
                "forbidden_substrings": ["{name}", "{project}"],
            },
        ],
        "criteria_hint": "输入「超弟」和「记账本」，输出应包含这两个词。",
        "fallback_quiz": {
            "summary": "巩固 L2：input() 接变量、中英文符号区分、花括号填变量名。",
            "mcq": [
                {
                    "id": "q1",
                    "question": '为什么 input（"你好"） 会立刻报 SyntaxError？',
                    "options": ["不能写中文提示语", "用了中文全角括号（），代码符号必须用英文 ()", "少写了 print", "input 必须大写"],
                    "answer_index": 1,
                    "explanation": "引号里面的文字可以写中文，但引号外面的括号、引号、冒号必须是英文半角。",
                },
                {
                    "id": "q2",
                    "question": '只写 input("你住哪：") 而不在左边写 city =，结果会怎样？',
                    "options": ["立刻语法报错", "答案无处存放被丢掉，后面用 {city} 会报 NameError", "自动存进 city", "自动打印出来"],
                    "answer_index": 1,
                    "explanation": "必须用「变量名 = input(...)」把回答接住，后面才能通过变量名使用它。",
                },
            ],
            "coding_challenge": {
                "title": "小实战：城市问候卡",
                "prompt": "修好中文括号并给 print 补上 f，让输入「上海」时输出包含「坐标上海」。",
                "starter_code": (
                    'city = input（"城市："）\n'
                    'print("坐标{city}")\n'
                ),
                "test_stdin": "上海",
                "expected_substrings": ["坐标上海"],
                "forbidden_substrings": ["{city}"],
                "hint": "把中文括号换英文 ()，给 print 引号前加上 f。",
            },
        },
    },
    {
        "id": "L03_float",
        "level": "L3",
        "day": "L3 · 第 1 周",
        "new_concept": "float() 文字转数字与 :.1f",
        "title": "分钟自动换算小时（数据类型转换）",
        "goal": "修复“文字不能直接除以 60”的报错，输入 90 分钟时算出并打印 1.5 小时（保留 1 位小数）。",
        "tips": "input() 拿回来的永远是文字（如 \"90\"），先套一层 float(...) 变成数字，才能除以 60！",
        "cheatsheet": (
            'raw = input("输入数字：")      # 得到文字 "90"\n'
            'num = float(raw)              # 变成小数 90.0\n'
            'ans = num / 60                # 可以做加减乘除了\n'
            'print(f"结果是 {ans:.1f}")    # :.1f 表示保留 1 位小数'
        ),
        "starter_code": (
            '# 直接运行会因类型不匹配报错，请修正\n'
            'name = input("称呼：")\n'
            '# TODO 1：用 float(...) 将输入转为小数\n'
            'minutes = input("分钟数（纯数字）：")\n'
            '\n'
            '# TODO 2：换算为小时\n'
            'hours = minutes / 60\n'
            '\n'
            'print(f"{name}：{minutes} 分钟 = {hours:.1f} 小时")\n'
        ),
        "reference_code": (
            'name = input("称呼：")\n'
            'minutes = float(input("分钟数（纯数字）："))\n'
            'hours = minutes / 60\n'
            'print(f"{name}：{minutes} 分钟 = {hours:.1f} 小时")\n'
        ),
        "default_stdin": "超弟\n90",
        "expected_substrings": ["超弟", "1.5"],
        "forbidden_substrings": [],
        "additional_tests": [
            {"name": "150 分钟", "stdin": "小林\n150", "expected_substrings": ["小林", "2.5"]},
        ],
        "criteria_hint": "输入 超弟 和 90 后，输出应包含 超弟 和 1.5。",
        "fallback_quiz": {
            "summary": "巩固 L3：str 与 float 的区别、除法换算与小数位格式化。",
            "mcq": [
                {
                    "id": "q1",
                    "question": '执行 x = input("填数字：")（输入 60），紧接着算 x / 60 会发生什么？',
                    "options": ["得到 1.0", "报 TypeError：文字不能除以数字", "得到 1", "得到 \"1\""],
                    "answer_index": 1,
                    "explanation": "input() 永远返回文字（str），必须先 float(x) 或 int(x) 转数字再运算。",
                },
                {
                    "id": "q2",
                    "question": "想把 1.6666667 打印成干净的 1.7，f-string 里应该怎么写？",
                    "options": ["{hours}", "{hours:1}", "{hours:.1f}", "{hours/1}"],
                    "answer_index": 2,
                    "explanation": ":.1f 表示四舍五入保留 1 位小数（:.2f 则是保留 2 位）。",
                },
            ],
            "coding_challenge": {
                "title": "小实战：秒数换算成分钟",
                "prompt": "修复下面代码，让输入 150 秒时输出包含「2.5 分钟」。",
                "starter_code": (
                    'seconds = input("秒数：")\n'
                    'mins = seconds / 60\n'
                    'print(f"等于 {mins:.1f} 分钟")\n'
                ),
                "test_stdin": "150",
                "expected_substrings": ["2.5 分钟"],
                "forbidden_substrings": [],
                "hint": "把第 1 行改成 seconds = float(input(\"秒数：\"))。",
            },
        },
    },
    {
        "id": "L04_if",
        "level": "L4",
        "day": "L4 · 第 1 周",
        "new_concept": "单层 if / else 条件判断",
        "title": "让程序学会做判断（if 与 else）",
        "goal": "补全 if / else 判断：如果学习时长 >= 30 分钟，打印「今日达标」，否则打印「继续加油」。",
        "tips": "if 和 else 末尾必须有英文冒号 :；它们下面的代码要统一向右缩进 4 个空格（按一次 Tab）。",
        "cheatsheet": (
            'score = 80\n'
            'if score >= 60:        # 条件后必须有英文冒号 :\n'
            '    print("及格")      # 缩进 4 格，条件成立才跑\n'
            'else:                  # 否则，也要带英文冒号 :\n'
            '    print("再努力")'
        ),
        "starter_code": (
            '# L4 任务：根据今天的学习分钟数，自动给出鼓励反馈\n'
            'minutes = int(input("今天学了多少分钟："))\n'
            '\n'
            '# TODO：把条件补全（判断 minutes >= 30），注意行尾冒号和缩进！\n'
            'if minutes >= 999:\n'
            '    print("今日达标")\n'
            'else:\n'
            '    print("继续加油")\n'
        ),
        "reference_code": (
            'minutes = int(input("今天学了多少分钟："))\n'
            'if minutes >= 30:\n'
            '    print("今日达标")\n'
            'else:\n'
            '    print("继续加油")\n'
        ),
        "default_stdin": "45",
        "expected_substrings": ["今日达标"],
        "forbidden_substrings": ["继续加油"],
        "additional_tests": [
            {
                "name": "低于目标", "stdin": "5",
                "expected_substrings": ["继续加油"], "forbidden_substrings": ["今日达标"],
            },
            {
                "name": "恰好达标", "stdin": "30",
                "expected_substrings": ["今日达标"], "forbidden_substrings": ["继续加油"],
            },
        ],
        "criteria_hint": "输入 45 分钟时，只应该打印「今日达标」，不能打印「继续加油」。",
        "fallback_quiz": {
            "summary": "巩固 L4：比较运算符（>=, ==）、冒号规则与 if/else 分支。",
            "mcq": [
                {
                    "id": "q1",
                    "question": "在 Python 里，判断变量 a 是否等于 10，应该写哪一个？",
                    "options": ["if a = 10:", "if a == 10:", "if a == 10", "if a === 10:"],
                    "answer_index": 1,
                    "explanation": "一个 = 是赋值，两个 == 才是判断相等，且行尾必须加英文冒号 :。",
                },
                {
                    "id": "q2",
                    "question": "下面代码输入 20 时会打印什么？\nif x >= 30:\n    print('A')\nelse:\n    print('B')",
                    "options": ["A", "B", "A 和 B 都打印", "什么都不打印"],
                    "answer_index": 1,
                    "explanation": "20 >= 30 不成立，所以跳过 if 分支，执行 else 分支打印 B。",
                },
            ],
            "coding_challenge": {
                "title": "小实战：判断视频算不算长视频",
                "prompt": "修复语法并改对条件：当秒数 >= 60 时打印「长视频」，否则打印「短视频」（测试输入 75）。",
                "starter_code": (
                    'sec = int(input("视频秒数："))\n'
                    'if sec >= 60\n'
                    '    print("短视频")\n'
                    'else\n'
                    '    print("长视频")\n'
                ),
                "test_stdin": "75",
                "expected_substrings": ["长视频"],
                "forbidden_substrings": ["短视频"],
                "hint": "补上 if 和 else 后面的英文冒号 :，并把两个打印文案对调。",
            },
        },
    },
    {
        "id": "L05_list",
        "level": "L5",
        "day": "L5 · 第 1 周",
        "new_concept": "列表 []（清单：取值、追加、算长度）",
        "title": "单独攻克列表（管理一组素材）",
        "goal": "往 shots 列表里追加一个新镜头「海边日出」，打印第 2 个镜头（下标 1）以及总镜头数 3。",
        "tips": "Python 列表从 0 开始数：[0] 是第 1 个，[1] 是第 2 个；用 列表.append(新元素) 往末尾添加。",
        "cheatsheet": (
            'fruits = ["苹果", "香蕉"]\n'
            'fruits.append("橘子")     # 往末尾追加一项\n'
            'print(fruits[1])          # 取第 2 个元素 -> 香蕉\n'
            'print(len(fruits))        # 算一共有几个 -> 3'
        ),
        "starter_code": (
            '# L5 任务：管理一个视频镜头列表（先不混字典，专注练列表！）\n'
            'shots = ["办公室熄屏", "雪山攀登"]\n'
            '\n'
            '# TODO 1：用 shots.append("海边日出") 往末尾加第 3 个镜头\n'
            '\n'
            '# TODO 2：把 [0] 改成正确的下标，打印第 2 个镜头「雪山攀登」\n'
            'print(shots[0])\n'
            '\n'
            '# TODO 3：打印总个数（应输出 3）\n'
            'print(len(shots))\n'
        ),
        "reference_code": (
            'shots = ["办公室熄屏", "雪山攀登"]\n'
            'shots.append("海边日出")\n'
            'print(shots[1])\n'
            'print(len(shots))\n'
        ),
        "default_stdin": "",
        "expected_substrings": ["雪山攀登", "3"],
        "forbidden_substrings": ["办公室熄屏"],
        "criteria_hint": "输出应打印第 2 个镜头「雪山攀登」和总数「3」，不能打印第 1 个镜头「办公室熄屏」。",
        "fallback_quiz": {
            "summary": "巩固 L5：列表从 0 开始计数的下标规则、append() 和 len()。",
            "mcq": [
                {
                    "id": "q1",
                    "question": 'items = ["A", "B", "C"]，那么 items[2] 是什么？',
                    "options": ['"A"', '"B"', '"C"', "报错 IndexError"],
                    "answer_index": 2,
                    "explanation": "下标从 0 开始：0->A，1->B，2->C。",
                },
                {
                    "id": "q2",
                    "question": "想往列表 tasks 末尾加一项 \"写代码\"，正确写法是？",
                    "options": ['tasks.add("写代码")', 'tasks.append("写代码")', 'append(tasks, "写代码")', 'tasks + "写代码"'],
                    "answer_index": 1,
                    "explanation": "列表追加元素用 .append(...)。",
                },
            ],
            "coding_challenge": {
                "title": "小实战：取出最后一个技能并统计数量",
                "prompt": "往 skills 里追加 \"Docker\"，然后打印下标为 2 的元素（Docker）和总个数 3。",
                "starter_code": (
                    'skills = ["Python", "API"]\n'
                    '# 在这里追加 "Docker"\n'
                    '\n'
                    'print(skills[0])\n'
                    'print(len(skills))\n'
                ),
                "test_stdin": "",
                "expected_substrings": ["Docker", "3"],
                "forbidden_substrings": ["Python"],
                "hint": '用 skills.append("Docker")，再把 skills[0] 改成 skills[2]。',
            },
        },
    },
    {
        "id": "L06_dict",
        "level": "L6",
        "day": "L6 · 第 1 周",
        "new_concept": "字典 {} 键值对",
        "title": "读取字典字段（常见接口数据格式）",
        "goal": "从单层字典 response 里取出 status 和 message 并打印。",
        "tips": "先用变量接住字典取值（如 msg = response[\"message\"]），再放入 f-string，避免引号嵌套出错。",
        "cheatsheet": (
            'user = {\n'
            '    "name": "超弟",\n'
            '    "level": 6\n'
            '}\n'
            'n = user["name"]\n'
            'print(f"用户：{n}")'
        ),
        "starter_code": (
            '# 单层字典取值练习\n'
            'response = {\n'
            '    "status": "ok",\n'
            '    "message": "数据读取完成",\n'
            '    "code": 200\n'
            '}\n'
            '\n'
            '# TODO 1：从 response 取出 "status"\n'
            'st = ""\n'
            '\n'
            '# TODO 2：从 response 取出 "message"\n'
            'msg = ""\n'
            '\n'
            'print(f"状态：{st}")\n'
            'print(f"内容：{msg}")\n'
        ),
        "reference_code": (
            'response = {\n'
            '    "status": "ok",\n'
            '    "message": "数据读取完成",\n'
            '    "code": 200\n'
            '}\n'
            'st = response["status"]\n'
            'msg = response["message"]\n'
            'print(f"状态：{st}")\n'
            'print(f"内容：{msg}")\n'
        ),
        "default_stdin": "",
        "expected_substrings": ["ok", "数据读取完成"],
        "forbidden_substrings": [],
        "criteria_hint": "从字典 response 取出 status 和 message 并打印。",
        "fallback_quiz": {
            "summary": "巩固 L6：字典键值对写法、中括号按键取值与 KeyError 预防。",
            "mcq": [
                {
                    "id": "q1",
                    "question": '给定 info = {"title": "刻度失效", "sec": 56}，怎么取出 56？',
                    "options": ['info[1]', 'info["sec"]', 'info("sec")', 'info.56'],
                    "answer_index": 1,
                    "explanation": "字典没有 0/1 顺序下标，必须用中括号加键名 info[\"sec\"] 取值。",
                },
                {
                    "id": "q2",
                    "question": '如果 info 里没有 "author" 这个键，写 info["author"] 会报什么错？',
                    "options": ["SyntaxError", "KeyError", "ZeroDivisionError", "自动返回 0"],
                    "answer_index": 1,
                    "explanation": "查不到键名会报 KeyError；想安全读取不报错可以用 info.get(\"author\", \"未知\")。",
                },
            ],
            "coding_challenge": {
                "title": "小实战：取出接口返回的消耗积分",
                "prompt": "从 result 字典中取出 \"status\" 和 \"cost\" 并打印出来（输出包含 ok 和 5）。",
                "starter_code": (
                    'result = {"status": "ok", "cost": 5}\n'
                    '# 修复下面两行\n'
                    'st = ""\n'
                    'c = 0\n'
                    'print(f"状态：{st}，消耗：{c}")\n'
                ),
                "test_stdin": "",
                "expected_substrings": ["ok", "5"],
                "forbidden_substrings": [],
                "hint": '写成 st = result["status"] 和 c = result["cost"]。',
            },
        },
    },
    {
        "id": "L07_for",
        "level": "L7",
        "day": "L7 · 第 1 周",
        "new_concept": "单层 for 循环（让电脑自动重复）",
        "title": "用 for 循环批量处理清单",
        "goal": "写一个单层 for 循环，把 3 个镜头依次打印成「生成中：xxx」（只练 1 层缩进）。",
        "tips": "for 临时变量 in 列表: 末尾必须有英文冒号 :，下面缩进 4 格的代码会自动对列表里每一项执行一遍。",
        "cheatsheet": (
            'names = ["小红", "小明"]\n'
            'for n in names:           # 每次把列表里的下一项放进 n\n'
            '    print(f"你好，{n}")   # 缩进 4 格，自动跑两遍'
        ),
        "starter_code": (
            '# L7 任务：用 for 循环依次打印下面 3 个镜头（不要手写 3 行 print！）\n'
            'shots = ["办公室熄屏", "雪山攀登", "海边日出"]\n'
            '\n'
            '# TODO：修复下面循环的语法，并用 print(f"生成中：{s}") 打印每一项\n'
            'for s in shots\n'
            'print(f"生成中：{s}")\n'
        ),
        "reference_code": (
            'shots = ["办公室熄屏", "雪山攀登", "海边日出"]\n'
            'for s in shots:\n'
            '    print(f"生成中：{s}")\n'
        ),
        "default_stdin": "",
        "expected_substrings": ["生成中：办公室熄屏", "生成中：雪山攀登", "生成中：海边日出"],
        "forbidden_substrings": [],
        "criteria_hint": "三行输出需要依次包含「生成中：办公室熄屏」「生成中：雪山攀登」「生成中：海边日出」。",
        "fallback_quiz": {
            "summary": "巩固 L7：for 循环冒号、缩进以及临时变量的含义。",
            "mcq": [
                {
                    "id": "q1",
                    "question": "下面循环会打印几次？\nfor x in [10, 20, 30, 40]:\n    print(x)",
                    "options": ["1 次", "3 次", "4 次", "无限次"],
                    "answer_index": 2,
                    "explanation": "列表里有 4 个元素，for 循环就会自动执行 4 次。",
                },
                {
                    "id": "q2",
                    "question": "for 循环下面那一行的 print 忘了缩进 4 个空格，会报什么错？",
                    "options": ["IndentationError（缩进错误）", "KeyError", "NameError", "不会报错"],
                    "answer_index": 0,
                    "explanation": "冒号下面的代码块必须缩进，否则 Python 不知道循环里要做什么。",
                },
            ],
            "coding_challenge": {
                "title": "小实战：批量问候列表里的朋友",
                "prompt": "补全 for 循环，依次打印「嗨，小明」和「嗨，小红」。",
                "starter_code": (
                    'friends = ["小明", "小红"]\n'
                    '# 在下面写 2 行 for 循环\n'
                ),
                "test_stdin": "",
                "expected_substrings": ["嗨，小明", "嗨，小红"],
                "forbidden_substrings": [],
                "hint": '写 for f in friends: 回车缩进 4 格写 print(f"嗨，{f}")。',
            },
        },
    },
    {
        "id": "L08_for_if",
        "level": "L8",
        "day": "L8 · 第 1 周",
        "new_concept": "组合技：for 里套 if 筛选",
        "title": "批量筛选达标记录（带反向防作弊判题）",
        "goal": "遍历 records，只打印 >= 30 分钟的达标记录（如果把 20 或 15 也打印出来，判题会直接拦下！）。",
        "tips": "这是你第一次写两层缩进：for 下面缩进 4 格写 if，if 下面再缩进 4 格（共 8 格）写 print。",
        "cheatsheet": (
            'nums = [5, 12, 3, 20]\n'
            'for n in nums:            # 第 1 层\n'
            '    if n >= 10:           # 缩进 4 格\n'
            '        print(n)          # 缩进 8 格，只打印 12 和 20'
        ),
        "starter_code": (
            '# L8 任务：只筛选出 >= 30 分钟的记录并打印\n'
            'records = [20, 45, 60, 15, 50]\n'
            '\n'
            '# TODO：把下面改成“只有 m >= 30 时才打印”，别把 20 和 15 打印出来！\n'
            'for m in records:\n'
            '    print(f"达标：{m} 分钟")\n'
        ),
        "reference_code": (
            'records = [20, 45, 60, 15, 50]\n'
            'for m in records:\n'
            '    if m >= 30:\n'
            '        print(f"达标：{m} 分钟")\n'
        ),
        "default_stdin": "",
        "expected_substrings": ["45", "60", "50"],
        "forbidden_substrings": ["20", "15"],
        "criteria_hint": "只能打印 45、60、50；如果输出里出现 20 或 15 说明筛选条件还没生效。",
        "fallback_quiz": {
            "summary": "巩固 L8：两层缩进结构与列表条件过滤。",
            "mcq": [
                {
                    "id": "q1",
                    "question": "在 for 里嵌套 if 时，if 里面的 print 应该缩进几格？",
                    "options": ["0 格", "4 格", "8 格（两次 Tab）", "随便缩进"],
                    "answer_index": 2,
                    "explanation": "for 管的内容缩进 4 格，if 管的内容再多缩进 4 格，一共 8 格。",
                },
                {
                    "id": "q2",
                    "question": '怎么判断文件名 f 里有没有包含 "1080p" 这几个字？',
                    "options": ['if "1080p" in f:', 'if f == "1080p":', 'if "1080p" has f:', 'if f.1080p:'],
                    "answer_index": 0,
                    "explanation": "in 关键字可以判断一段小文字是不是包含在另一段文字（或列表）里。",
                },
            ],
            "coding_challenge": {
                "title": "小实战：只保留 1080p 视频文件",
                "prompt": "用 for 套 if，只打印包含 \"1080p\" 的文件名（不能把 720p 打印出来）。",
                "starter_code": (
                    'files = ["a_720p.mp4", "b_1080p.mp4", "c_1080p.mp4"]\n'
                    'for f in files:\n'
                    '    print(f)\n'
                ),
                "test_stdin": "",
                "expected_substrings": ["b_1080p.mp4", "c_1080p.mp4"],
                "forbidden_substrings": ["a_720p.mp4"],
                "hint": '在 for 里面加一行 if "1080p" in f:，再把 print(f) 多缩进 4 格。',
            },
        },
    },
    {
        "id": "L09_func",
        "level": "L9",
        "day": "L9 · 第 1 周",
        "new_concept": "函数 def + return（造可复用工具）",
        "title": "把逻辑打包成工具函数（def 与 return）",
        "goal": "补全 min_to_hours(minutes) 函数里的 return，让两次调用分别打印 1.5 和 2.5（不能出现 None！）。",
        "tips": "函数如果没有 return，调用它就会拿到空值 None！以后给 AI 写工具函数，全靠 return 把结果交出去。",
        "cheatsheet": (
            'def double(x):            # def 定义工具名和入口参数\n'
            '    ans = x * 2           # 缩进 4 格写处理步骤\n'
            '    return ans            # 把结果交回给外面！\n'
            '\n'
            'print(double(5))          # 调用工具 -> 输出 10'
        ),
        "starter_code": (
            '# L9 任务：下面函数算出了结果，但忘了交回给外面，现在运行会打印 None！\n'
            'def min_to_hours(minutes):\n'
            '    hours = round(minutes / 60, 1)\n'
            '    # TODO：在这里补上一行 return，把 hours 返回出去\n'
            '\n'
            'print(min_to_hours(90))\n'
            'print(min_to_hours(150))\n'
        ),
        "reference_code": (
            'def min_to_hours(minutes):\n'
            '    hours = round(minutes / 60, 1)\n'
            '    return hours\n'
            '\n'
            'print(min_to_hours(90))\n'
            'print(min_to_hours(150))\n'
        ),
        "default_stdin": "",
        "expected_substrings": ["1.5", "2.5"],
        "forbidden_substrings": ["None"],
        "criteria_hint": "需要打印 1.5 和 2.5，不能打印 None。",
        "fallback_quiz": {
            "summary": "巩固 L9：def 定义、参数传递与 return 返回值的意义。",
            "mcq": [
                {
                    "id": "q1",
                    "question": "一个函数算完结果但没写 return，外部 print(这个函数()) 会打印什么？",
                    "options": ["0", "None", "报错", "自动打印最后一个变量"],
                    "answer_index": 1,
                    "explanation": "没有 return 的函数默认返回 None（什么都没有）。",
                },
                {
                    "id": "q2",
                    "question": "写 AI 工具函数（Tool Calling）时为什么一定要用 return 而不是只写 print？",
                    "options": ["print 太慢", "return 才能把结果传回给大模型继续推理，print 只能给人看", "print 不能打印中文", "return 只能返回数字"],
                    "answer_index": 1,
                    "explanation": "程序和 AI 模型靠函数的 return 返回值交换数据。",
                },
            ],
            "coding_challenge": {
                "title": "小实战：计算视频总时长工具",
                "prompt": "补全 calc_total(clips, sec) 函数，返回 clips * sec，使打印结果包含 56 且不含 None。",
                "starter_code": (
                    'def calc_total(clips, sec):\n'
                    '    total = clips * sec\n'
                    '    # 补上 return\n'
                    '\n'
                    'print(calc_total(7, 8))\n'
                ),
                "test_stdin": "",
                "expected_substrings": ["56"],
                "forbidden_substrings": ["None"],
                "hint": "在函数体内加上 return total。",
            },
        },
    },
    {
        "id": "L10_json",
        "level": "L10",
        "day": "L10 · 第 2 周",
        "new_concept": "json.loads() 解析文本",
        "title": "解析 JSON 字符串（接口常用格式）",
        "goal": "用 json.loads() 把一段原始 JSON 文本转成字典，提取标题和第 2 个镜头。",
        "tips": "网络接口发回来的是 JSON 字符串，需要先用 json.loads(文本) 解析为字典才能按键取值。",
        "cheatsheet": (
            'import json\n'
            'raw_text = \'{"title": "测试", "tags": ["A", "B"]}\'\n'
            'data = json.loads(raw_text)   # 把 JSON 字符串解析为字典\n'
            't = data["title"]\n'
            'second = data["tags"][1]'
        ),
        "starter_code": (
            '# 网络接口返回的原始 JSON 字符串解析练习\n'
            'import json\n'
            '\n'
            'raw_response = \'{"title": "刻度失效", "shots": ["办公室熄屏", "雪山攀登", "海边日出"]}\'\n'
            '\n'
            '# TODO 1：用 json.loads(raw_response) 解析成字典 data\n'
            'data = {}\n'
            '\n'
            '# TODO 2：取出 title 与 shots 的第 2 项（雪山攀登）\n'
            'title = data.get("title", "")\n'
            'second_shot = ""\n'
            '\n'
            'print(f"标题：{title}")\n'
            'print(f"第2镜：{second_shot}")\n'
        ),
        "reference_code": (
            'import json\n'
            '\n'
            'raw_response = \'{"title": "刻度失效", "shots": ["办公室熄屏", "雪山攀登", "海边日出"]}\'\n'
            'data = json.loads(raw_response)\n'
            'title = data["title"]\n'
            'second_shot = data["shots"][1]\n'
            '\n'
            'print(f"标题：{title}")\n'
            'print(f"第2镜：{second_shot}")\n'
        ),
        "default_stdin": "",
        "expected_substrings": ["标题：刻度失效", "第2镜：雪山攀登"],
        "forbidden_substrings": ["办公室熄屏"],
        "criteria_hint": "需要正确解析 JSON 并打印出「标题：刻度失效」和「第2镜：雪山攀登」。",
        "fallback_quiz": {
            "summary": "巩固 L10：json.loads() 反序列化与字典嵌套列表取值。",
            "mcq": [
                {
                    "id": "q1",
                    "question": "大模型通过网络返回了一段 JSON 字符串 text，把它变成 Python 字典用哪个函数？",
                    "options": ["json.loads(text)", "json.dumps(text)", "dict(text)", "str(text)"],
                    "answer_index": 0,
                    "explanation": "loads（load string）是把 JSON 文字变字典；dumps 是反过来把字典变 JSON 文字。",
                },
                {
                    "id": "q2",
                    "question": '对于 data = {"shots": ["S1", "S2", "S3"]}，取出 "S2" 应该怎么写？',
                    "options": ['data["shots"][1]', 'data["shots"][2]', 'data[0][1]', 'data["S2"]'],
                    "answer_index": 0,
                    "explanation": "先按键名取列表 data[\"shots\"]，再按 0 起始下标取第 2 项 [1]。",
                },
            ],
            "coding_challenge": {
                "title": "小实战：解析模型回复与积分",
                "prompt": "用 json.loads() 解析下面字符串，打印出 reply（你好）和 cost（5）。",
                "starter_code": (
                    'import json\n'
                    'raw = \'{"reply": "你好", "cost": 5}\'\n'
                    '# 用 json.loads 解析 raw 并打印两个值\n'
                    'data = {}\n'
                    'print(data.get("reply", ""), data.get("cost", 0))\n'
                ),
                "test_stdin": "",
                "expected_substrings": ["你好", "5"],
                "forbidden_substrings": [],
                "hint": "把 data = {} 改成 data = json.loads(raw)。",
            },
        },
    },
    {
        "id": "L11_rag_tool",
        "level": "L11",
        "day": "L11 · 第 3 周",
        "new_concept": "关键词文本检索函数",
        "title": "编写本地笔记检索函数",
        "goal": "补全 search_notes(all_notes, keyword)，返回所有包含 keyword 的笔记列表。",
        "tips": "组合函数、列表、for 和 if，就能写出一个可复用的文本检索函数。",
        "cheatsheet": (
            'def find_items(items, key):\n'
            '    matched = []\n'
            '    for text in items:\n'
            '        if key in text:\n'
            '            matched.append(text)\n'
            '    return matched'
        ),
        "starter_code": (
            '# 组合 函数 + 列表 + for + if，写一个本地笔记检索函数\n'
            'notes = [\n'
            '    "Docker 可以用 --network none 禁用容器网络",\n'
            '    "剪辑短视频前 3 秒要交代核心冲突",\n'
            '    "配置文件里的密钥不要提交到公共仓库"\n'
            ']\n'
            '\n'
            'def search_notes(all_notes, keyword):\n'
            '    matched = []\n'
            '    # TODO：遍历 all_notes，如果 keyword in item，就 matched.append(item)\n'
            '    \n'
            '    return matched\n'
            '\n'
            'hits = search_notes(notes, "网络")\n'
            'print(f"命中 {len(hits)} 条：")\n'
            'for h in hits:\n'
            '    print("-", h)\n'
        ),
        "reference_code": (
            'notes = [\n'
            '    "Docker 可以用 --network none 禁用容器网络",\n'
            '    "剪辑短视频前 3 秒要交代核心冲突",\n'
            '    "配置文件里的密钥不要提交到公共仓库"\n'
            ']\n'
            '\n'
            'def search_notes(all_notes, keyword):\n'
            '    matched = []\n'
            '    for item in all_notes:\n'
            '        if keyword in item:\n'
            '            matched.append(item)\n'
            '    return matched\n'
            '\n'
            'hits = search_notes(notes, "网络")\n'
            'print(f"命中 {len(hits)} 条：")\n'
            'for h in hits:\n'
            '    print("-", h)\n'
        ),
        "default_stdin": "",
        "expected_substrings": ["命中 1 条", "--network none"],
        "forbidden_substrings": ["剪辑短视频", "密钥"],
        "criteria_hint": "搜索「网络」应精准命中 1 条，不应把无关笔记也打印出来。",
        "fallback_quiz": {
            "summary": "巩固 L11：RAG 检索本质、空列表收集模式与工具函数设计。",
            "mcq": [
                {
                    "id": "q1",
                    "question": "RAG（检索增强生成）的核心流程顺序是怎样的？",
                    "options": [
                        "先让 AI 随便猜 -> 再删文档",
                        "先从资料库捞出最相关的几段 -> 再把这些段落放进 Prompt 让 AI 照着回答",
                        "把 1000 本书直接全部塞进 1 次对话",
                        "只训练新模型",
                    ],
                    "answer_index": 1,
                    "explanation": "先检索出精准片段再交给大模型总结，既省 Token 又大幅减少胡说八道。",
                },
                {
                    "id": "q2",
                    "question": "在 search_notes 里，为什么要在循环外面先写 matched = []？",
                    "options": [
                        "如果写在循环里面，每次循环都会把之前找到的清空",
                        "Python 强制规定",
                        "为了加快网速",
                        "没有区别",
                    ],
                    "answer_index": 0,
                    "explanation": "收集篮子必须在循环外面准备好，循环里只管往篮子里 append。",
                },
            ],
            "coding_challenge": {
                "title": "小实战：捞出所有报错日志",
                "prompt": "补全循环，把 logs 里包含 \"ERROR\" 的行加入 errs 并打印个数（应为 2，不能含 OK）。",
                "starter_code": (
                    'logs = ["INFO ok", "ERROR timeout", "INFO done", "ERROR key missing"]\n'
                    'errs = []\n'
                    '# 遍历 logs，把含 "ERROR" 的追加进 errs\n'
                    '\n'
                    'print(len(errs), errs)\n'
                ),
                "test_stdin": "",
                "expected_substrings": ["2", "timeout", "key missing"],
                "forbidden_substrings": ["INFO ok"],
                "hint": '写 for line in logs: 缩进写 if "ERROR" in line: 再缩进写 errs.append(line)。',
            },
        },
    },
    {
        "id": "L12_safety",
        "level": "L12",
        "day": "L12 · 第 4 周",
        "new_concept": "try/except 容错与路径校验",
        "title": "异常捕获与安全路径检查",
        "goal": "1) 用 try/except 拦截非法输入「1天」；2) 补全路径检查函数，拒绝含 \"..\" 的越权路径。",
        "tips": "真实程序需要同时处理两类风险：用户输错格式导致崩溃（try/except）、恶意路径越界读文件（校验 ..）。",
        "cheatsheet": (
            'try:\n'
            '    n = float(raw)\n'
            'except ValueError:\n'
            '    print("请输入纯数字")\n'
            '\n'
            'if ".." in path:\n'
            '    return False'
        ),
        "starter_code": (
            '# 容错与路径安全练习\n'
            'raw = input("输入学习分钟数：")  # 测试输入为「1天」\n'
            '\n'
            '# TODO 1：用 try / except ValueError 包住转换，失败时打印「请输入纯数字」\n'
            'minutes = float(raw)\n'
            'print(f"换算结果：{minutes / 60:.1f} 小时")\n'
            '\n'
            '# TODO 2：补全路径检查函数，包含 ".." 时返回 False\n'
            'def is_safe_path(path):\n'
            '    return True\n'
            '\n'
            'print("安全路径检查：", is_safe_path("day01/hello.py"))\n'
            'print("危险路径检查：", is_safe_path("../../Windows/System32"))\n'
        ),
        "reference_code": (
            'raw = input("输入学习分钟数：")\n'
            'try:\n'
            '    minutes = float(raw)\n'
            '    print(f"换算结果：{minutes / 60:.1f} 小时")\n'
            'except ValueError:\n'
            '    print("请输入纯数字")\n'
            '\n'
            'def is_safe_path(path):\n'
            '    if ".." in path:\n'
            '        return False\n'
            '    return True\n'
            '\n'
            'print("安全路径检查：", is_safe_path("day01/hello.py"))\n'
            'print("危险路径检查：", is_safe_path("../../Windows/System32"))\n'
        ),
        "default_stdin": "1天",
        "expected_substrings": ["请输入纯数字", "安全路径检查： True", "危险路径检查： False"],
        "forbidden_substrings": ["危险路径检查： True"],
        "additional_tests": [
            {
                "name": "合法数字", "stdin": "90",
                "expected_substrings": ["1.5 小时", "安全路径检查： True", "危险路径检查： False"],
                "forbidden_substrings": ["请输入纯数字", "危险路径检查： True"],
            },
        ],
        "criteria_hint": "输入「1天」时不能崩溃，要打印「请输入纯数字」，且危险路径必须返回 False！",
        "fallback_quiz": {
            "summary": "巩固 L12：异常捕获 try/except、防路径穿越与 AI 沙盒防御思维。",
            "mcq": [
                {
                    "id": "q1",
                    "question": "为什么沙盒文件接口必须拦截包含 \"..\" 的路径（如 ../../secret.txt）？",
                    "options": [
                        "因为文件名不能有两个点",
                        "防止攻击者或被提示词注入的 AI 沿着上级目录翻出沙盒偷看宿主机私密文件",
                        "为了让硬盘转得更快",
                        "只是美观规范",
                    ],
                    "answer_index": 1,
                    "explanation": ".. 代表上一级目录，不做路径校验就会发生经典的「路径穿越（Path Traversal）」漏洞。",
                },
                {
                    "id": "q2",
                    "question": "给 float(input()) 套上 try / except ValueError 的核心好处是？",
                    "options": [
                        "把汉字自动变成 100",
                        "当用户误输入非数字时程序不会直接红屏崩溃，而是给出友好提示",
                        "让小数运算更快",
                        "可以跳过 input",
                    ],
                    "answer_index": 1,
                    "explanation": "线上真实应用面对的永远是不可预测的用户输入，try/except 是最基本的容错护盾。",
                },
            ],
            "coding_challenge": {
                "title": "小实战：防除以 0 崩溃",
                "prompt": "用 try / except ZeroDivisionError 包住除法，当输入 0 时优雅打印「不能除以0」而不报错。",
                "starter_code": (
                    'n = int(input("除数："))\n'
                    'print(100 / n)\n'
                ),
                "test_stdin": "0",
                "expected_substrings": ["不能除以0"],
                "forbidden_substrings": [],
                "hint": '用 try: 包住 print(100 / n)，下面写 except ZeroDivisionError: 打印 "不能除以0"。',
            },
        },
    },
    {
        "id": "free_lab",
        "level": "自由",
        "day": "自由练习",
        "new_concept": "同步本地文件",
        "title": "自由编写 / 同步本地 .py 文件",
        "goal": "自由运行任何 Python 代码，或在上方选择本地 ai-dev-30days 目录下的 .py 文件同步检查。",
        "tips": "每次点击「运行」都会记录步骤改动，方便回看和对比。",
        "cheatsheet": (
            '# 可在上方「同步文件」选择 day01/hello.py，勾选自动监听后在 VS Code 保存即同步。'
        ),
        "starter_code": (
            '# 自由练习区\n'
            'print("环境已就绪")\n'
        ),
        "reference_code": 'print("环境已就绪")\n',
        "default_stdin": "",
        "expected_substrings": [],
        "forbidden_substrings": [],
        "criteria_hint": "",
        "fallback_quiz": {
            "summary": "通用 AI 应用开发与沙盒安全核心测验。",
            "mcq": [
                {
                    "id": "q1",
                    "question": "下列哪种做法最符合 AI 应用开发的密钥安全规范？",
                    "options": [
                        "把 API Key 直接写在 .py 代码第一行并上传到 GitHub",
                        "把 API Key 存在本地 .env 或配置文件，并加入 .gitignore 不上传",
                        "把 API Key 写在代码注释里",
                        "发在聊天群里备份",
                    ],
                    "answer_index": 1,
                    "explanation": "密钥绝不写死在源码里，更不能提交到公开代码仓库。",
                },
                {
                    "id": "q2",
                    "question": "为什么要把 AI 生成的未知代码放进 Docker 沙盒里运行？",
                    "options": [
                        "为了让字号变大",
                        "为了隔离文件、断开网络、限制内存与运行时间，防止误删或泄露宿主机数据",
                        "因为 Python 不能在 Windows 直接运行",
                        "为了让代码跑得更慢",
                    ],
                    "answer_index": 1,
                    "explanation": "沙盒的核心价值是安全隔离、资源限额与用完即焚。",
                },
            ],
            "coding_challenge": {
                "title": "小实战：打印 1 到 3 的平方",
                "prompt": "用 for 循环打印 [1, 2, 3] 里每个数字的平方（输出应包含 1、4、9）。",
                "starter_code": (
                    'nums = [1, 2, 3]\n'
                    'for n in nums:\n'
                    '    print(n)\n'
                ),
                "test_stdin": "",
                "expected_substrings": ["1", "4", "9"],
                "forbidden_substrings": [],
                "hint": "把 print(n) 改成 print(n * n)。",
            },
        },
    },
]

TOTAL_CORE_LESSONS = sum(1 for item in LESSONS if item["id"] != "free_lab")


def get_lesson_by_id(lesson_id: str) -> dict:
    for item in LESSONS:
        if item["id"] == lesson_id:
            return item
    return LESSONS[0]
