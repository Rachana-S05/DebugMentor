"""Extracts structured error info from a real Python traceback (no LLM involved)."""
import re

FRAME_RE = re.compile(r'File "[^"]*student_code\.py", line (\d+)')

# Fallback concept per error type (the LLM may give a more specific one).
DEFAULT_CONCEPTS = {
    "SyntaxError": "Python Syntax", "IndentationError": "Indentation",
    "TabError": "Indentation", "NameError": "Variables",
    "TypeError": "Data Types", "ValueError": "Data Types / Conversion",
    "IndexError": "Lists & Indexing", "KeyError": "Dictionaries",
    "ZeroDivisionError": "Arithmetic", "AttributeError": "Objects & Methods",
    "ImportError": "Modules", "ModuleNotFoundError": "Modules",
    "FileNotFoundError": "File Handling", "RecursionError": "Functions / Recursion",
    "TimeoutError": "Loops", "UnboundLocalError": "Variables & Scope",
}


def analyze_error(code: str, stderr: str) -> dict:
    lines = [l for l in stderr.strip().splitlines() if l.strip()]
    last = lines[-1] if lines else ""
    if ":" in last:
        etype, msg = [p.strip() for p in last.split(":", 1)]
    else:
        etype, msg = (last.strip() or "RuntimeError"), ""
    if not re.fullmatch(r"[A-Za-z_][\w.]*", etype):
        etype, msg = "RuntimeError", last
    etype = etype.split(".")[-1]

    frames = FRAME_RE.findall(stderr)
    line_no = int(frames[-1]) if frames else None  # innermost frame in the student's file

    src = code.splitlines()
    context, relevant = "", ""
    if line_no and 1 <= line_no <= len(src):
        lo, hi = max(1, line_no - 2), min(len(src), line_no + 2)
        context = "\n".join(f"{n}{'>' if n == line_no else ' '} {src[n-1]}" for n in range(lo, hi + 1))
        relevant = src[line_no - 1].strip()
    clean_tb = re.sub(r'File "[^"]*student_code\.py"', 'File "student_code.py"', stderr).strip()

    return {"error_type": etype, "error_message": msg, "line_number": line_no,
            "relevant_code": relevant, "context": context, "traceback": clean_tb,
            "default_concept": DEFAULT_CONCEPTS.get(etype, "General Python")}
