"""Input validation. Every validator takes the raw value and returns the clean
value, or raises SMSError with a message that can be shown to the user."""
import re
from datetime import date, datetime

from .errors import SMSError

EMAIL_RE = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")
PHONE_RE = re.compile(r"^\+?\d{10,13}$")
CODE_RE = re.compile(r"^[A-Za-z0-9-]{2,10}$")


def _text(value, label, max_len, required=True):
    value = (value or "").strip()
    if not value:
        if required:
            raise SMSError(f"{label} is required.")
        return None
    if len(value) > max_len:
        raise SMSError(f"{label} must be at most {max_len} characters.")
    return value


def roll_no(value):
    v = _text(value, "Roll number", 20)
    if not re.match(r"^[A-Za-z0-9/-]+$", v):
        raise SMSError("Roll number can only contain letters, digits, '-' and '/'.")
    return v.upper()


def name(value, label="Name"):
    v = _text(value, label, 50)
    if not re.match(r"^[A-Za-z][A-Za-z .'-]*$", v):
        raise SMSError(f"{label} can only contain letters, spaces, '.', ''' and '-'.")
    return v.title()


def first_name(value):
    return name(value, "First name")


def last_name(value):
    return name(value, "Last name")


def email(value):
    v = _text(value, "Email", 100).lower()
    if not EMAIL_RE.match(v):
        raise SMSError("Enter a valid email address (e.g. name@example.com).")
    return v


def phone(value):
    v = _text(value, "Phone", 15, required=False)
    if v is None:
        return None
    v = v.replace(" ", "").replace("-", "")
    if not PHONE_RE.match(v):
        raise SMSError("Phone must be 10-13 digits (optional leading +).")
    return v


def address(value):
    return _text(value, "Address", 255, required=False)


def parse_date(value, label="Date"):
    if isinstance(value, date):
        return value
    v = _text(value, label, 10)
    try:
        return datetime.strptime(v, "%Y-%m-%d").date()
    except ValueError:
        raise SMSError(f"{label} must be in YYYY-MM-DD format (e.g. 2004-08-25).") from None


def dob(value):
    d = parse_date(value, "Date of birth")
    age = (date.today() - d).days / 365.25
    if age < 3 or age > 100:
        raise SMSError("Date of birth gives an unrealistic age (must be between 3 and 100).")
    return d


def admission_date(value):
    d = parse_date(value, "Admission date")
    if d > date.today():
        raise SMSError("Admission date cannot be in the future.")
    return d


def gender(value):
    v = _text(value, "Gender", 1).upper()
    if v not in ("M", "F", "O"):
        raise SMSError("Gender must be M, F or O.")
    return v


def course_code(value):
    v = _text(value, "Course code", 10)
    if not CODE_RE.match(v):
        raise SMSError("Course code must be 2-10 letters/digits (e.g. CS101).")
    return v.upper()


def course_name(value):
    return _text(value, "Course name", 100)


def department(value):
    return _text(value, "Department", 50, required=False)


def credits(value):
    try:
        n = int(str(value).strip())
    except ValueError:
        raise SMSError("Credits must be a whole number.") from None
    if not 1 <= n <= 10:
        raise SMSError("Credits must be between 1 and 10.")
    return n


def marks(value):
    try:
        m = round(float(str(value).strip()), 2)
    except ValueError:
        raise SMSError("Marks must be a number.") from None
    if not 0 <= m <= 100:
        raise SMSError("Marks must be between 0 and 100.")
    return m


def positive_int(value, label="ID"):
    try:
        n = int(str(value).strip())
    except ValueError:
        raise SMSError(f"{label} must be a number.") from None
    if n <= 0:
        raise SMSError(f"{label} must be positive.")
    return n


STUDENT_VALIDATORS = {
    "roll_no": roll_no, "first_name": first_name, "last_name": last_name, "email": email,
    "phone": phone, "dob": dob, "gender": gender, "address": address,
    "admission_date": admission_date,
}
STUDENT_REQUIRED = ("roll_no", "first_name", "last_name", "email", "dob", "gender")

COURSE_VALIDATORS = {
    "course_code": course_code, "course_name": course_name,
    "credits": credits, "department": department,
}
COURSE_REQUIRED = ("course_code", "course_name", "credits")


def clean(data, validators, required=(), partial=False):
    """Validate a dict. partial=True (updates) only checks the keys supplied."""
    unknown = set(data) - set(validators)
    if unknown:
        raise SMSError(f"Unknown field(s): {', '.join(sorted(unknown))}")
    if not partial:
        for key in required:
            if key not in data:
                raise SMSError(f"{key.replace('_', ' ').capitalize()} is required.")
    return {key: validators[key](value) for key, value in data.items()}
