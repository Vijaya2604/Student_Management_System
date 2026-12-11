#!/usr/bin/env python3
"""Start the Student Management System:  python main.py"""
from sms.cli import main

if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        print("\n\n  Goodbye!")
