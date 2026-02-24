---
name: validate
description: Validate AI Interactive Review Instructions against the legal intake platform's authoring contract. Flags violations and lets you accept/reject each fix individually. Use when checking instructions for conflicts with the system's JSON schema, one-question-per-turn design, or phase isolation.
allowed-tools: Read, Bash(python *)
disable-model-invocation: true
---

# Instruction Validator

## Purpose

Validate AI Interactive Review Instructions against the legal intake platform's authoring contract. Flag violations, suggest fixes, and let the user accept or reject each fix individually. Accepted fixes are applied deterministically via a Python script — the LLM never edits the file directly.

## Reference Files

Before validating, read these files to understand the platform:

1. **System Context** — `reference/system-context.md` — How the agent works (JSON schema, node behavior, phase model, UI capabilities)
2. **Rules** — `reference/rules.md` — The authoring contract (IR-1 through IR-8, S-1, S-3) with violation patterns and examples

## Task

When the user provides instructions to validate:

1. Read `reference/system-context.md` to understand the platform constraints
2. Read `reference/rules.md` to load the validation rules and the "Do Not Change" section
3. Read the instructions the user provides (either pasted directly or as a file path)
4. For each rule (IR-1 through IR-8, S-1, S-3), scan the instructions for matching violation patterns
5. Save ALL violations to a JSON file at `violations.json` in the current working directory using the schema below
6. Then present violations ONE AT A TIME to the user for accept/reject

## Important

- **Respect the "Do Not Change" section in rules.md.** Branching logic, domain terminology, section ordering, and legal content are never violations.
- **Quote the EXACT text** from the instructions for the `original` field — it must match the file content character-for-character so the Python script can find and replace it.
- **Keep replacements minimal** — change only what the rule requires. Do not rephrase surrounding text.
- If a rule finds no violations, skip it entirely.

## Violations JSON Schema

Save to `violations.json` in the current working directory:

```json
{
  "source_file": "path/to/instructions.md",
  "total_violations": 12,
  "violations": [
    {
      "id": 1,
      "rule": "IR-1",
      "severity": "BREAKS",
      "location": "General Instruction (line 10)",
      "original": "exact text from file that violates the rule",
      "replacement": "exact text to replace it with",
      "reason": "One sentence explaining why this conflicts"
    }
  ]
}
```

Rules for the JSON:
- `original` must be an EXACT substring of the source file (copy-paste, not paraphrased)
- `replacement` is the fixed version. Empty string "" means remove entirely.
- Each violation is independent — applying one does not affect others

## Interactive Review Flow

After saving the violations JSON, **group violations by rule ID** before presenting to the user.

### For rules with a SINGLE violation — show individually:

```
Violation — IR-3 (BREAKS)
Location: General Instruction (line 10)

  ORIGINAL: "allow a free text input describing how they would like the provision changed"
  REPLACE:  "" (remove entirely)
  Reason: Agent cannot control UI — input is always free text.

Accept this change? (yes/no)
```

- **yes** → Run: `python scripts/apply-fix.py "path/to/instructions.md" "violations.json" <id>`
- **no** → Skip.

### For rules with MULTIPLE violations — show as a group:

```
IR-1 — No custom JSON fields (BREAKS) — 3 violations:

  1. Location: General Instruction (line 10)
     ORIGINAL: "present the results to the user along with a Risk Level (LOW/MEDIUM/HIGH)..."
     REPLACE:  "In your analysis_and_findings, present your findings and include your risk assessment..."

  2. Location: Section 1.1 (line 24)
     ORIGINAL: "Risk Level: [LOW/MEDIUM/HIGH]. Do you agree..."
     REPLACE:  "In your analysis_and_findings, present [topic findings] and assess risk..."

  3. Location: Section 1.2 (line 34)
     ORIGINAL: "Risk Level: [LOW/MEDIUM/HIGH]. Do you agree..."
     REPLACE:  "In your analysis_and_findings, present [topic findings] and assess risk..."

Accept ALL IR-1 fixes? (yes / no / pick)
```

- **yes** → Run the Python script for ALL violation IDs in this group:
  `python scripts/apply-fix.py "path/to/instructions.md" "violations.json" <id1> <id2> <id3>`
- **no** → Skip all violations in this group.
- **pick** → Switch to individual mode for this group: present each violation one at a time with yes/no.

### After all rules are reviewed:

```
Done.
  Accepted: 9 (IR-1: 3, IR-2: 2, IR-3: 1, S-1: 3)
  Rejected: 2 (IR-5: 2)
  Instructions updated at: path/to/instructions.md
```

## Architecture Flags

After the interactive review, mention any patterns that rely on LLM approximation (e.g., conditional branching) as informational notes — not violations, just awareness items.

## Example Invocation

User: `/instruction-validator:validate instruction-analysis/non-strategic-and-non-software-vendor-intake/instructions.md`

→ Read reference files, validate, save violations JSON, walk through each violation interactively.
