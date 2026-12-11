"""Small console helpers: tables, prompts, confirmation."""
from .errors import SMSError


def fmt(value):
    return "-" if value is None else str(value)


def print_table(rows, columns):
    """rows: list of dicts. columns: list of (header, key)."""
    if not rows:
        print("  (no records)")
        return
    widths = [max(len(h), *(len(fmt(r[k])) for r in rows)) for h, k in columns]
    line = "+-" + "-+-".join("-" * w for w in widths) + "-+"
    print(line)
    print("| " + " | ".join(h.ljust(w) for (h, _), w in zip(columns, widths)) + " |")
    print(line)
    for r in rows:
        print("| " + " | ".join(fmt(r[k]).ljust(w) for (_, k), w in zip(columns, widths)) + " |")
    print(line)
    print(f"  {len(rows)} row(s)")


def heading(text):
    print("\n" + "=" * 60)
    print(f"  {text}")
    print("=" * 60)


def ask(label, validator=None, default=None, optional=False):
    """Prompt until the validator accepts the input.
    Enter keeps `default` (edit mode); '-' clears an optional field."""
    while True:
        hint = f" [{default}]" if default not in (None, "") else (" (optional)" if optional else "")
        raw = input(f"  {label}{hint}: ").strip()
        if not raw:
            if default is not None:
                return default if validator is None else validator(str(default))
            if optional:
                return None
        elif raw == "-" and optional:
            return None
        try:
            if validator is None:
                if not raw:
                    raise SMSError(f"{label} is required.")
                return raw
            return validator(raw)
        except SMSError as err:
            print(f"  ! {err}")


def confirm(question):
    return input(f"  {question} (y/N): ").strip().lower() in ("y", "yes")


def pause():
    input("\n  Press Enter to continue...")
