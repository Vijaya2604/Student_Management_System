"""Grade scale (identical to the CASE expression in the v_results view)."""
PASS_MARK = 50


def grade_for(marks):
    if marks is None:
        return None
    marks = float(marks)
    for limit, grade in ((90, "A+"), (80, "A"), (70, "B"), (60, "C"), (50, "D")):
        if marks >= limit:
            return grade
    return "F"
