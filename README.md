# Coding Agent

An LLM coding agent that reads, edits, and tests code — with tool calling, failure-aware retry, and an evaluation harness.

## Roadmap

- [x] Minimal LLM call
- [ ] Hand-written agent loop with tool calling
- [ ] Sandboxed tool execution (timeout + resource limits)
- [ ] Multi-file context retrieval
- [ ] Failure-aware retry with error feedback
- [ ] Evaluation harness (success rate / steps / cost)
- [ ] Streaming web UI
- [ ] Docker deployment

## Quick start

```bash
# 1. Create virtual environment
python -m venv .venv

# 2. Install dependencies
.venv\Scripts\python -m pip install -r requirements.txt

# 3. Configure credentials
copy .env.example .env
# then edit .env and fill in LLM_API_KEY

# 4. Run
.venv\Scripts\python hello_llm.py
```

## Project layout

```
coding-agent/
├── hello_llm.py        # minimal LLM call
├── requirements.txt
├── .env.example        # config template (.env is git-ignored)
└── README.md
```

## Design notes

1. **The agent loop is hand-written, no framework.** Frameworks hide the state
   management, retry, and context-handling logic that this project is meant
   to make explicit.
2. **Every step is observable.** Each tool call is logged so a run can be
   replayed and debugged after the fact.
3. **Nothing counts as done without an evaluation.** A feature without numbers
   is a feature that has not been measured.
