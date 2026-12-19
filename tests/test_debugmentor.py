"""Run: python -m unittest discover -s tests -v   (LLM is mocked; no API key needed)"""
import os, sys, tempfile, unittest
from unittest.mock import patch

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ["DEBUGMENTOR_DB"] = os.path.join(tempfile.mkdtemp(), "test.db")
os.environ["LLM_API_KEY"] = ""

from backend.execution.python_runner import run_python
from backend.analysis.error_analyzer import analyze_error
from backend.llm.diagnosis import LLMUnavailable
import app as app_module

FAKE = {"explanation": "Why it failed.", "concept": "Test Concept",
        "hint_level_1": "H1", "hint_level_2": "H2", "hint_level_3": "H3"}

CASES = [  # (name, code, expected error type or None)
    ("success", 'print("Hello World")', None),
    ("syntax", 'print("Hello"', "SyntaxError"),
    ("name", "print(x)", "NameError"),
    ("type", 'print("Age: " + 20)', "TypeError"),
    ("zero", "print(10 / 0)", "ZeroDivisionError"),
    ("index", "a = [1, 2, 3]\nprint(a[5])", "IndexError"),
    ("indent", 'if True:\nprint("Hello")', "IndentationError"),
]


class AnalyzerTests(unittest.TestCase):
    def test_cases(self):
        for name, code, expected in CASES:
            with self.subTest(name):
                r = run_python(code)
                if expected is None:
                    self.assertEqual(r["status"], "success")
                    self.assertEqual(r["stdout"].strip(), "Hello World")
                else:
                    self.assertEqual(r["status"], "error")
                    self.assertEqual(analyze_error(code, r["stderr"])["error_type"], expected)

    def test_index_details(self):
        code = "numbers = [10, 20, 30]\nprint(numbers[5])"
        info = analyze_error(code, run_python(code)["stderr"])
        self.assertEqual(info["line_number"], 2)
        self.assertEqual(info["error_message"], "list index out of range")
        self.assertEqual(info["relevant_code"], "print(numbers[5])")

    def test_timeout(self):
        r = run_python("while True:\n    pass", timeout=1)
        self.assertEqual(r["status"], "timeout")
        self.assertEqual(analyze_error("", r["stderr"])["error_type"], "TimeoutError")


class ApiTests(unittest.TestCase):
    def setUp(self):
        self.client = app_module.create_app().test_client()

    def run_code(self, code):
        return self.client.post("/api/run", json={"code": code})

    def test_validation(self):
        self.assertEqual(self.run_code("   ").status_code, 400)
        self.assertEqual(self.client.post("/api/run", data="junk").status_code, 400)
        self.assertEqual(self.client.post("/api/run", json={"code": 5}).status_code, 400)

    def test_llm_unavailable_still_runs(self):
        r = self.run_code("print(x)").get_json()
        self.assertEqual(r["status"], "error")
        self.assertFalse(r["ai_available"])
        self.assertEqual(r["error"]["error_type"], "NameError")

    def test_full_workflow(self):
        with patch.object(app_module, "diagnose", return_value=FAKE):
            r = self.run_code("a = [1, 2, 3]\nprint(a[5])").get_json()
            self.assertEqual(r["feedback"]["hint_level_1"], "H1")
            self.assertNotIn("hint_level_2", r["feedback"])       # not released yet
            aid = r["attempt_id"]
            self.assertEqual(self.client.post("/api/hint", json={"attempt_id": aid, "level": 3}).status_code, 400)
            self.assertEqual(self.client.post("/api/hint", json={"attempt_id": aid, "level": 2}).get_json()["hint"], "H2")
            self.assertEqual(self.client.post("/api/hint", json={"attempt_id": aid, "level": 3}).get_json()["hint"], "H3")
            self.run_code("a = [1, 2, 3]\nprint(a[2])")             # corrected version
        hist = self.client.get("/api/history").get_json()["attempts"]
        self.assertEqual([h["status"] for h in hist], ["success", "error"])
        self.assertEqual(hist[1]["hint_level_shown"], 3)
        stats = self.client.get("/api/stats").get_json()
        self.assertEqual((stats["total"], stats["successful"], stats["failed"]), (2, 1, 1))
        self.assertEqual(stats["most_common_error"], "IndexError")

    def test_other_students_cannot_read_hints(self):
        with patch.object(app_module, "diagnose", return_value=FAKE):
            aid = self.run_code("print(x)").get_json()["attempt_id"]
        other = app_module.create_app().test_client()
        self.assertEqual(other.post("/api/hint", json={"attempt_id": aid, "level": 2}).status_code, 404)


if __name__ == "__main__":
    unittest.main()
