"""
Deterministic fix applier for instruction validation.
Applies a single fix from violations.json to the instructions file using exact string replacement.

Usage:
    python apply-fix.py <instructions_file> <violations_json> <violation_id>

Example:
    python apply-fix.py instructions.md violations.json 1
"""

import json
import sys


def apply_fix(instructions_path: str, violations_path: str, violation_id: int):
    with open(instructions_path, "r", encoding="utf-8") as f:
        content = f.read()

    with open(violations_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    fix = None
    for v in data["violations"]:
        if v["id"] == violation_id:
            fix = v
            break

    if fix is None:
        print(f"Error: Violation #{violation_id} not found in {violations_path}")
        sys.exit(1)

    original = fix["original"]
    replacement = fix["replacement"]

    if original not in content:
        print(f"Error: Original text for #{violation_id} ({fix['rule']}) not found in file.")
        print(f"Expected: {repr(original[:100])}...")
        sys.exit(1)

    count = content.count(original)
    if count > 1:
        content = content.replace(original, replacement, 1)
        print(f"Warning: Original text appeared {count} times. Replaced first occurrence only.")
    else:
        content = content.replace(original, replacement, 1)

    with open(instructions_path, "w", encoding="utf-8") as f:
        f.write(content)

    rule = fix["rule"]
    location = fix["location"]

    if replacement == "":
        print(f"Applied #{violation_id} ({rule}): Removed text at {location}")
    else:
        print(f"Applied #{violation_id} ({rule}): Replaced text at {location}")


if __name__ == "__main__":
    if len(sys.argv) != 4:
        print("Usage: python apply-fix.py <instructions_file> <violations_json> <violation_id>")
        sys.exit(1)

    apply_fix(sys.argv[1], sys.argv[2], int(sys.argv[3]))
