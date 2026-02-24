"""
Deterministic fix applier for instruction validation.
Applies one or more fixes from violations.json to the instructions file using exact string replacement.

Usage:
    python apply-fix.py <instructions_file> <violations_json> <id1> [id2] [id3] ...

Examples:
    python apply-fix.py instructions.md violations.json 1
    python apply-fix.py instructions.md violations.json 5 6 7 8 9
"""

import json
import sys


def apply_fixes(instructions_path: str, violations_path: str, violation_ids: list[int]):
    with open(instructions_path, "r", encoding="utf-8") as f:
        content = f.read()

    with open(violations_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    violations_by_id = {v["id"]: v for v in data["violations"]}

    applied = []
    skipped = []

    for vid in violation_ids:
        fix = violations_by_id.get(vid)
        if fix is None:
            skipped.append(f"#{vid}: not found in violations.json")
            continue

        original = fix["original"]
        replacement = fix["replacement"]

        if original not in content:
            skipped.append(f"#{vid} ({fix['rule']}): original text not found in file")
            continue

        count = content.count(original)
        content = content.replace(original, replacement, 1)

        if count > 1:
            applied.append(f"#{vid} ({fix['rule']}): Replaced text at {fix['location']} (warning: {count} occurrences found, replaced first only)")
        else:
            applied.append(f"#{vid} ({fix['rule']}): Replaced text at {fix['location']}")

    with open(instructions_path, "w", encoding="utf-8") as f:
        f.write(content)

    for a in applied:
        print(f"Applied {a}")

    if skipped:
        for s in skipped:
            print(f"Skipped {s}")

    print(f"\nTotal: {len(applied)} applied, {len(skipped)} skipped")


if __name__ == "__main__":
    if len(sys.argv) < 4:
        print("Usage: python apply-fix.py <instructions_file> <violations_json> <id1> [id2] [id3] ...")
        sys.exit(1)

    instructions_path = sys.argv[1]
    violations_path = sys.argv[2]
    violation_ids = [int(x) for x in sys.argv[3:]]

    apply_fixes(instructions_path, violations_path, violation_ids)
