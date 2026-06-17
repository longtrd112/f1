from __future__ import annotations

import collections.abc as ca


def prompt_choice(title: str, options: ca.Sequence[str]) -> int:
    """
    Show a numbered menu; return the chosen 0-based index.
    Re-prompts on non-numbers and out-of-range numbers.
    """
    print(title)
    for i, option in enumerate(options, start=1):
        print(f"\t{i}. {option}")
    while True:
        raw = input(f"Select [1-{len(options)}]: ").strip()
        if not raw.isdigit():
            print("\tPlease enter a number.")
            continue
        choice = int(raw)
        if not (1 <= choice <= len(options)):
            print(f"\tEnter a number between 1 and {len(options)}.")
            continue
        return choice - 1
    raise RuntimeError


def prompt_int(label: str, is_optional: bool, min_value: int | None = None, max_value: int | None = None) -> int | None:
    """Prompt for a required integer, re-asking until valid and in range. Empty input returns None if `is_optional`."""
    while True:
        raw = input(f"{label}: ").strip()
        if raw == "" and is_optional:
            return None
        if not _is_int(raw):
            print("\tPlease enter a whole number.")
            continue
        value = int(raw)
        if min_value is not None and value < min_value:
            print(f"\tMust be at least {min_value}.")
            continue
        if max_value is not None and value > max_value:
            print(f"\tMust be at most {max_value}.")
            continue
        return value
    raise RuntimeError


def prompt_optional_int(label: str, *, min_value: int | None = None, max_value: int | None = None) -> int | None:
    """Prompt for an optional integer. Empty input returns None; otherwise validates like prompt_int."""
    while True:
        raw = input(f"{label}: ").strip()
        if raw == "":
            return None
        if not _is_int(raw):
            print("\tPlease enter a whole number, or leave empty.")
            continue
        value = int(raw)
        if min_value is not None and value < min_value:
            print(f"\tMust be at least {min_value}.")
            continue
        if max_value is not None and value > max_value:
            print(f"\tMust be at most {max_value}.")
            continue
        return value


def prompt_yes_no(label: str, *, default: bool = False) -> bool:
    """Yes/No prompt. Default applies on empty input. Shows y/N or Y/n to
    signal the default. Accepts y/yes/n/no (case-insensitive)."""
    hint = "Y/n" if default else "y/N"
    while True:
        raw = input(f"{label} [{hint}]: ").strip().lower()
        if raw == "":
            return default
        if raw in ("y", "yes"):
            return True
        if raw in ("n", "no"):
            return False
        print("\tPlease answer y or n.")


def _is_int(text: str) -> bool:
    """True if text is a base-10 integer, allowing a leading minus."""
    return text.lstrip("-").isdigit() and text not in ("", "-")
