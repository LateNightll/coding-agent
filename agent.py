"""
Agent loop：规划 -> 调工具 -> 观察 -> 再决策

整个项目最核心的几十行。写完它，你就知道市面上那些 Agent 框架
到底在做什么了——它们做的事情不会比这个文件复杂多少。

运行：
    .venv\\Scripts\\python agent.py "列一下当前目录有什么文件"
    .venv\\Scripts\\python agent.py "读一下 requirements.txt，告诉我装了什么依赖"
"""

import json
import os
import sys
from pathlib import Path

from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

client = OpenAI(
    api_key=os.getenv("LLM_API_KEY"),
    base_url=os.getenv("LLM_BASE_URL"),
)
MODEL = os.getenv("LLM_MODEL")

# Agent 能碰到的目录范围。所有文件操作都必须限制在这里面。
WORKDIR = Path(os.getenv("AGENT_WORKDIR", ".")).resolve()

# 防止模型陷入死循环：最多走这么多步就强制停下
MAX_STEPS = 10


# ============================================================
# 一、工具定义
#
# 注意：下面的 description 是写给【模型】看的，不是给人看的。
# 模型靠它判断「什么时候该用这个工具、参数怎么填」。
# 描述写得含糊，Agent 就会乱调工具 —— 这是最常见的问题来源。
# ============================================================

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "list_files",
            "description": "列出指定目录下的文件和子目录。不清楚有哪些文件时，先调用这个。",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {
                        "type": "string",
                        "description": "相对于工作目录的路径，根目录用 '.'",
                    }
                },
                "required": ["path"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "read_file",
            "description": "读取一个文本文件的完整内容。",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {
                        "type": "string",
                        "description": "相对于工作目录的文件路径",
                    }
                },
                "required": ["path"],
            },
        },
    },
]


# ============================================================
# 二、工具实现
# ============================================================

def _safe_path(path: str) -> Path:
    """解析相对路径，并确保结果位于WORKDIR内。

    拒绝穿越工作目录的路径（如"../../../etc/passwd"），
    这是 Agent 最典型的安全漏洞。
    避免模型读取到工作区之外的文件

    """
    target = (WORKDIR / path).resolve()
    if not target.is_relative_to(WORKDIR):
        raise ValueError(f"路径越界：{path}")
    return target


def list_files(path: str = ".") -> str:
    target = _safe_path(path)
    if not target.is_dir():
        return f"[错误] 不是目录: {path}"
    entries = sorted(target.iterdir())
    if not entries:
        return f"[空目录] {path}"
    lines = []
    for e in entries:
        mark = "/" if e.is_dir() else ""
        lines.append(f"{e.name}{mark}")
    return "\n".join(lines)


def read_file(path: str) -> str:
    target = _safe_path(path)
    if not target.is_file():
        return f"[错误] 文件不存在: {path}"
    try:
        return target.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        return f"[错误] 不是文本文件: {path}"


def execute_tool(name: str, args: dict) -> str:
    """防止工具调用失败让程序崩掉。

    工具可能会失败——文件不存在、参数缺失、路径非法、编码错误。
    把错误信息作为结果返回给模型，
    模型看到 "文件不存在" 会自己换个路径重试，这就是 Agent 的韧性。
    
    """
    try:
        if name == "list_files":
            return list_files(args.get("path", "."))
        if name == "read_file":
            return read_file(args.get("path", ""))
        return f"[错误] 未知工具: {name}"
    except Exception as e:
        return f"[错误] {e}"


# ============================================================
# 三、Agent 循环
# ============================================================

SYSTEM_PROMPT = """你是一个代码助手，可以调用工具来查看文件。
规则：
1. 不确定有哪些文件时，先用 list_files。
2. 需要看文件内容时，用 read_file。
3. 信息足够回答后，直接用文字回答，不要再调工具。
4. 最多调用 5 次工具，够了就回答。"""


def run_agent(question: str) -> str:
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": question},
    ]

    for step in range(1, MAX_STEPS + 1):
        # ---------- 步骤 1：把整段对话发给模型 ----------
        response = client.chat.completions.create(
            model=MODEL,
            messages=messages,
            tools=TOOLS,
        )
        msg = response.choices[0].message

        # ---------- 步骤 2：没有工具调用 = 模型认为可以回答了 ----------
        if not msg.tool_calls:
            return msg.content or "[模型没有返回内容]"

        # ---------- 步骤 3：模型要调工具 ----------
        # 必须把模型这条回复【原样】加进历史，否则后面的工具结果没有上下文，
        messages.append({
            "role": "assistant",
            "content": msg.content,
            "tool_calls": [tc.model_dump() for tc in msg.tool_calls],
        })

        # ---------- 步骤 4：执行工具，把结果塞回对话 ----------
        for tc in msg.tool_calls:
            name = tc.function.name
            try:
                args = json.loads(tc.function.arguments or "{}")
            except json.JSONDecodeError:
                args = {}

            print(f"  [step {step}] 调用 {name}({args})")
            result = execute_tool(name, args)
            preview = result.replace("\n", " ")[:60]
            print(f"           -> {preview}{'...' if len(result) > 60 else ''}")

            # 把工具结果追加成一条消息
            # 格式（字段名不能错）：
            #   {"role": "tool", "tool_call_id": tc.id, "content": result}
            # tool_call_id 必须对上 tc.id，模型靠它把结果和调用配对。
            # 如果有多个 tool_call，每个都必须有一条对应的 tool 消息，少一条接口就报错。
            messages.append({
                "role" : "tool",
                "tool_call_id" : tc.id,
                "content" : result,
            })

    return f"[已达最大步数 {MAX_STEPS}，任务中止]"


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print('用法: python agent.py "你的问题"')
        sys.exit(1)

    question = " ".join(sys.argv[1:])
    print(f"\n问题: {question}\n{'=' * 60}")

    answer = run_agent(question)

    print(f"{'=' * 60}\n回答:\n{answer}\n")
