"""Data-access functions (a light model layer)."""
from contextlib import closing
from .database import get_conn


def _run(fn):
    with closing(get_conn()) as c, c:
        return fn(c)


def ensure_student(sid):
    _run(lambda c: c.execute("INSERT OR IGNORE INTO students(id) VALUES (?)", (sid,)))


def save_attempt(sid, code, status, output, error=None, feedback=None, hint_level=0):
    def work(c):
        aid = c.execute("INSERT INTO attempts(student_id, code, status, output, hint_level_shown) "
                        "VALUES (?,?,?,?,?)", (sid, code, status, output, hint_level)).lastrowid
        if error:
            c.execute("INSERT INTO errors(attempt_id, error_type, error_message, line_number, concept) "
                      "VALUES (?,?,?,?,?)", (aid, error["error_type"], error["error_message"],
                                             error["line_number"], error["concept"]))
        if feedback:
            c.execute("INSERT INTO feedback(attempt_id, explanation, hint_level_1, hint_level_2, hint_level_3) "
                      "VALUES (?,?,?,?,?)", (aid, feedback["explanation"], feedback["hint_level_1"],
                                             feedback["hint_level_2"], feedback["hint_level_3"]))
        return aid
    return _run(work)


def get_feedback(sid, aid):
    """Feedback row for an attempt owned by this student, or None."""
    return _run(lambda c: c.execute(
        "SELECT f.*, a.hint_level_shown FROM feedback f JOIN attempts a ON a.id=f.attempt_id "
        "WHERE a.id=? AND a.student_id=?", (aid, sid)).fetchone())


def raise_hint_level(sid, aid, level):
    _run(lambda c: c.execute("UPDATE attempts SET hint_level_shown=MAX(hint_level_shown, ?) "
                             "WHERE id=? AND student_id=?", (level, aid, sid)))


def list_attempts(sid, limit=100):
    rows = _run(lambda c: c.execute(
        "SELECT a.id, a.code, a.status, a.output, a.hint_level_shown, a.created_at, "
        "e.error_type, e.error_message, e.line_number, e.concept, f.explanation "
        "FROM attempts a LEFT JOIN errors e ON e.attempt_id=a.id "
        "LEFT JOIN feedback f ON f.attempt_id=a.id "
        "WHERE a.student_id=? ORDER BY a.id DESC LIMIT ?", (sid, limit)).fetchall())
    return [dict(r) for r in rows]
