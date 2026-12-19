"""Progressive hints: the server only releases a level when the student asks for it."""
HINT_KEYS = {1: "hint_level_1", 2: "hint_level_2", 3: "hint_level_3"}


def get_hint(feedback, level):
    key = HINT_KEYS.get(level)
    return feedback[key] if key and feedback and feedback[key] else None
