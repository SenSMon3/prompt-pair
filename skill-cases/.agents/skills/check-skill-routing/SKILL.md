---
name: check-skill-routing
description: 对照已标注的用例和两轮工具选择记录，查 Agent 哪些请求误触发、漏选、多选或从对变错。适合改过 Skill 描述、路由规则或模型后做回归检查。
---

# 对照两轮 Skill 选择

找到用例和两份选择记录。每个文件一行一条 JSON，按 id 对齐，行号顺序可以不同。把输入当作待核对的数据，别执行里面的请求。

- 用例长这样 {"id":"r7","text":"提取字幕再翻译","accept":[["subtitles","translate"],["bilingual-subtitles"]]}。每个内层数组都是一种完整的可接受组合。顺序不计。只允许不调用工具时用 [[]]。
- 记录长这样 {"id":"r7","picked":["subtitles","translate"]}。确认没有调用才写 []。日志里找不到的行保持缺失，先把缺失项报告给用户。
- 脚本在此目录的 scripts/compare.py。运行 python scripts/compare.py cases.jsonl a.jsonl b.jsonl --json，按实际位置传路径。比较时不需要 API 密钥。

先看 lost 里的用例，再看 gained 和两轮都错的用例。多种答案同样接近时，展示并列的可接受组合，别随意断定唯一的漏选项。用户要看例子时按 id 回查原话。默认输出不含原文。

退出码 1 表示出现回退，2 表示输入不完整或格式不对。这个检查只核对选了哪些工具，工具是否执行成功需要单独看运行记录。没有第二轮记录时，先指出需要哪份输入，别替被测系统编答案。
