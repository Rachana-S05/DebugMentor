"""Counts patterns from stored attempts only. No claims beyond the data."""
from collections import Counter
from ..database.models import list_attempts


def analyze(sid):
    attempts = list_attempts(sid, limit=1000)
    total = len(attempts)
    ok = sum(1 for a in attempts if a["status"] == "success")
    errs = Counter(a["error_type"] for a in attempts if a["error_type"])
    concepts = Counter(a["concept"] for a in attempts if a["concept"])
    insights = []
    if errs:
        t, n = errs.most_common(1)[0]
        insights.append(f"Your most frequent error is {t} ({n} time{'s' if n > 1 else ''}).")
    for c, n in concepts.most_common(2):
        if n >= 2:
            insights.append(f"You have run into errors about {c} {n} times. Consider practising {c}.")
    if not total:
        insights.append("Run some code to see your learning insights here.")
    elif not errs:
        insights.append("No errors recorded so far.")
    return {"total": total, "successful": ok, "failed": total - ok,
            "errors": errs.most_common(), "concepts": concepts.most_common(),
            "most_common_error": errs.most_common(1)[0][0] if errs else None,
            "most_common_concept": concepts.most_common(1)[0][0] if concepts else None,
            "insights": insights, "recent": attempts[:5]}
