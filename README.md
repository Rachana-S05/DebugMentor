# DebugMentor - Intelligent Error Diagnosis & Learning Support

DebugMentor is a Flask web app that helps beginner Python students understand *why* their program failed.
It runs the student's code with the real Python interpreter, extracts the actual traceback, asks an LLM to
explain the error, and releases hints one level at a time. It keeps an attempt history and reports recurring mistakes.
It is **not** a compiler and the LLM never decides what the error is.

## Features
- Code editor with line numbers, Tab indent, Ctrl+Enter to run, Clear editor / Clear output
- Real execution with 5 s timeout; stdout, stderr and return status captured
- Error analysis from the traceback: type, message, line, code context
- LLM explanation + related concept + 3 progressive hints (Level 2 and 3 are only sent by the server when requested, in order)
- Success feedback without calling the LLM
- Attempt history (code, status, output, error, explanation, hint level, concept)
- Mistake-pattern analysis and dashboard (counts only; no psychological claims)
- Works without the LLM: shows "AI feedback is currently unavailable..."

## Architecture
Student -> Python runner -> output or error -> error analyzer -> LLM diagnosis -> feedback panel -> SQLite history -> mistake analysis -> retry.

| Module | Role |
|---|---|
| `backend/execution/python_runner.py` | subprocess execution with timeout |
| `backend/analysis/error_analyzer.py` | traceback parsing |
| `backend/llm/diagnosis.py` | prompt + LLM call + JSON validation |
| `backend/llm/hints.py` | hint-level release |
| `backend/database/` | schema + data access (SQLite, plain SQL) |
| `backend/analytics/mistake_analysis.py` | counts, insights |
| `app.py` | routes and validation |

## Technologies
Python 3, Flask, SQLite, HTML/CSS/vanilla JS. LLM over HTTPS via `urllib` (default: Anthropic Messages API; no extra packages).

## Setup
```
python -m venv venv
venv\Scripts\activate          # Windows
source venv/bin/activate       # macOS/Linux
pip install -r requirements.txt
copy .env.example .env         # cp on macOS/Linux, then put your key in LLM_API_KEY
python app.py
```
Open http://127.0.0.1:5000. The SQLite database (`debugmentor.db`) is created automatically on first run.
`LLM_API_URL` / `LLM_MODEL` can be changed in `.env`. Never commit `.env`.

## Tests
`python -m unittest discover -s tests -v` (LLM mocked, no key needed). Manual examples:

| Code | Expected |
|---|---|
| `print("Hello World")` | success |
| `print("Hello"` | SyntaxError |
| `print(x)` | NameError |
| `print("Age: " + 20)` | TypeError |
| `print(10 / 0)` | ZeroDivisionError |
| `a = [1, 2, 3]` + `print(a[5])` | IndexError, line 2 |
| `if True:` + `print("Hello")` | IndentationError |
| fix `a[5]` to `a[2]` | success |

## Database schema
`students(id, created_at)`, `attempts(id, student_id, code, status, output, hint_level_shown, created_at)`,
`errors(id, attempt_id, error_type, error_message, line_number, concept)`,
`feedback(id, attempt_id, explanation, hint_level_1..3)`. See `backend/database/database.py`.
Students are anonymous browser sessions (cookie); there is no login.

## Security limitations
**This is NOT a sandbox.** Student code runs as a subprocess with the server's OS permissions: it can read files
and use the network. Only a timeout, output cap and clean environment are applied. Run it only locally or in a
trusted classroom. For production use isolated execution (Docker/gVisor/Firecracker) with CPU, memory, no-network and
filesystem limits, plus authentication and rate limiting. Code is also sent to the LLM provider.

## Future enhancements
Docker-based sandbox, login, PostgreSQL, syntax highlighting (e.g. CodeMirror), exercises, teacher view, multiple-error handling.
