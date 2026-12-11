"""
第 0 周作业：跑通第一次 LLM 调用

运行方式（在 coding-agent 目录下）：
    .venv\\Scripts\\python hello_llm.py

这个文件很短，但它是后面所有东西的地基。
看懂它 = 你已经理解了 90% 的 LLM 应用是怎么工作的：
    拼 messages -> 发请求 -> 拿到回复
"""

import os
import sys

from dotenv import load_dotenv
from openai import OpenAI

# ---------- 1. 读配置 ----------
load_dotenv()  # 从 .env 文件加载环境变量

api_key = os.getenv("LLM_API_KEY")
base_url = os.getenv("LLM_BASE_URL")
model = os.getenv("LLM_MODEL")

# 配置缺失时给出明确提示，而不是抛一个看不懂的报错
missing = [k for k, v in {
    "LLM_API_KEY": api_key,
    "LLM_BASE_URL": base_url,
    "LLM_MODEL": model,
}.items() if not v or v.startswith("sk-这里")]
if missing:
    print(f"[配置缺失] 请先在 .env 里填好: {', '.join(missing)}")
    print("提示：复制 .env.example 为 .env，然后填进去")
    sys.exit(1)

# ---------- 2. 创建客户端 ----------
# OpenAI 的 SDK 是事实标准，DeepSeek / 通义 / 本地模型都兼容它
client = OpenAI(api_key=api_key, base_url=base_url)

# ---------- 3. 构造消息 ----------
# messages 是一个列表，每个元素是 {"role": ..., "content": ...}
#   system    系统设定，决定模型的角色和行为
#   user      用户说的话
#   assistant 模型说的话（多轮对话时放历史）
messages = [
    {"role": "system", "content": "你是一个简洁的技术助手，回答不超过三句话。"},
    {"role": "user", "content": "用一句话解释什么是 AI Agent。"},
]

# ---------- 4. 发送请求 ----------
response = client.chat.completions.create(
    model=model,
    messages=messages,
    temperature=0.7,  # 0 = 最确定，1 = 最发散。做 Agent 时通常调低
)

# ---------- 5. 取结果 ----------
content = response.choices[0].message.content
print("=" * 60)
print(content)
print("=" * 60)

# usage 里有 token 消耗，后面算成本要用
print(f"输入 token : {response.usage.prompt_tokens}")
print(f"输出 token : {response.usage.completion_tokens}")
print(f"合计 token : {response.usage.total_tokens}")


# ============================================================
# 跑通之后，做这三个练习（改这个文件就行，不用新建）：
#
# 练习 1：把 system 改掉，让模型扮演一个"毒舌代码审查员"，
#         再问它「print('hello') 这行代码有什么问题」。
#         —— 体会 system prompt 对输出的影响有多大。
#
# 练习 2：把 temperature 改成 0，同一个问题跑 5 次，
#         看输出是否完全一致；再改成 1.5 跑 5 次。
#         —— 体会采样的随机性。
#
# 练习 3（最重要）：用 client.chat.completions.create(..., stream=True)
#         把输出改成流式（一个字一个字蹦出来）。
#         —— 这是第 5 周前端"打字机效果"的基础，
#            也是 Agent 产品体验的关键。
# ============================================================
