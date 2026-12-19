"""DebugMentor - Flask entry point. Run: python app.py"""
import os, secrets, sys
from flask import Flask, jsonify, render_template, request, session

from backend.execution.python_runner import run_python
from backend.analysis.error_analyzer import analyze_error
from backend.llm.diagnosis import diagnose, LLMUnavailable
from backend.llm.hints import get_hint
from backend.database import models
from backend.database.database import init_db
from backend.analytics.mistake_analysis import analyze

MAX_CODE_CHARS = 20_000


def load_env(path=".env"):
    """Tiny .env reader so no extra dependency is needed."""
    if os.path.exists(path):
        for line in open(path, encoding="utf-8"):
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip())


def create_app():
    load_env()
    app = Flask(__name__)
    app.secret_key = os.environ.get("FLASK_SECRET_KEY") or secrets.token_hex(16)
    app.config["MAX_CONTENT_LENGTH"] = 100_000
    init_db()

    def student_id():
        if "sid" not in session:
            session["sid"] = secrets.token_hex(8)
            session.permanent = True
        models.ensure_student(session["sid"])
        return session["sid"]

    @app.route("/")
    def index():
        return render_template("index.html")

    @app.route("/dashboard")
    def dashboard():
        return render_template("dashboard.html")

    @app.route("/history")
    def history():
        return render_template("history.html")

    @app.post("/api/run")
    def api_run():
        data = request.get_json(silent=True)
        code = data.get("code") if isinstance(data, dict) else None
        if not isinstance(code, str) or not code.strip():
            return jsonify(error="Please write some Python code first."), 400
        if len(code) > MAX_CODE_CHARS:
            return jsonify(error="Code is too long (limit 20,000 characters)."), 400
        sid = student_id()
        timeout = int(os.environ.get("EXEC_TIMEOUT_SECONDS", "5"))
        result = run_python(code, timeout)
        resp = {"status": result["status"], "output": result["stdout"], "attempt_id": None,
                "saved": True, "error": None, "feedback": None, "ai_available": None}

        if result["status"] == "success":
            try:
                resp["attempt_id"] = models.save_attempt(sid, code, "success", result["stdout"])
            except Exception:
                resp["saved"] = False
            return jsonify(resp)

        info = analyze_error(code, result["stderr"])
        previous = "none"
        try:
            last = models.list_attempts(sid, limit=1)
            if last and last[0]["error_type"]:
                previous = f"The previous attempt failed with {last[0]['error_type']}: {last[0]['error_message']}"
        except Exception:
            pass
        feedback = None
        try:
            feedback = diagnose(code, info, previous)
            info["concept"] = feedback["concept"]
            resp["ai_available"] = True

        except LLMUnavailable as exc:
            print(f"\n[Gemini AI Error] {exc}", flush=True)
            info["concept"] = info["default_concept"]
            resp["ai_available"] = False

        except Exception as exc: 
            print(
                f"\n[Unexpected AI Error] {type(exc).__name__}: {exc}",
                flush=True,
            )
            info["concept"] = info["default_concept"]
            resp["ai_available"] = False
        try:
            resp["attempt_id"] = models.save_attempt(
                sid, code, result["status"], result["stdout"], info, feedback, 1 if feedback else 0)
        except Exception:
            resp["saved"] = False
        resp["error"] = {k: info[k] for k in ("error_type", "error_message", "line_number",
                                              "relevant_code", "concept", "traceback")}
        if feedback:  # only level 1 is released now; 2 and 3 are fetched on request
            resp["feedback"] = {"explanation": feedback["explanation"],
                                "hint_level_1": feedback["hint_level_1"]}
        return jsonify(resp)

    @app.post("/api/hint")
    def api_hint():
        data = request.get_json(silent=True) or {}
        aid, level = data.get("attempt_id"), data.get("level")
        if not isinstance(aid, int) or level not in (2, 3):
            return jsonify(error="Invalid request."), 400
        sid = student_id()
        fb = models.get_feedback(sid, aid)
        if not fb:
            return jsonify(error="No hints found for this attempt."), 404
        if fb["hint_level_shown"] < level - 1:
            return jsonify(error=f"Please view Level {level - 1} first."), 400
        models.raise_hint_level(sid, aid, level)
        return jsonify(level=level, hint=get_hint(fb, level))

    @app.get("/api/history")
    def api_history():
        return jsonify(attempts=models.list_attempts(student_id()))

    @app.get("/api/stats")
    def api_stats():
        return jsonify(analyze(student_id()))

    @app.errorhandler(404)
    def not_found(_):
        return jsonify(error="Not found."), 404

    @app.errorhandler(500)
    def server_error(_):
        return jsonify(error="Something went wrong on the server."), 500

    return app


if __name__ == "__main__":
    create_app().run(host="127.0.0.1", port=5000, debug="--debug" in sys.argv)
