# Instruction Validator Plugin

A Claude Code plugin that validates AI Interactive Review Instructions against the legal intake platform's authoring contract. Flags violations of platform constraints without modifying original instructions — then lets you accept or reject each fix individually.

## What it does

The legal intake platform has a fixed architecture: a JSON response schema with 3 fields, one-question-per-turn design, isolated interview and summary phases, and a text-only chat interface. Instruction authors often write things the system cannot execute — because they don't have visibility into these constraints.

This plugin checks instructions against 10 rules (8 interactive review + 2 summary) and flags every violation with the exact text, the rule it breaks, and a suggested fix.

### Rules checked

| Rule | Constraint | Severity |
|------|-----------|----------|
| IR-1 | No custom JSON fields (risk_level, recommendations don't exist) | BREAKS |
| IR-2 | No cross-phase output (interview can't pass data to summary) | BREAKS |
| IR-3 | No UI control instructions (no checkboxes, dropdowns — always free text) | BREAKS |
| IR-4 | No cross-turn state accumulation (no "maintain a running list") | BREAKS |
| IR-5 | One question per turn (multi-step chains collapse into one response) | DEGRADES |
| IR-6 | suggested_answers compliance (max 3, submittable, no "Other") | DEGRADES |
| IR-7 | No role redefinition (system prompt already defines the role) | DEGRADES |
| IR-8 | No "PHASE" labels (phase is an internal state variable) | BREAKS |
| S-1 | Markdown format required (ALL CAPS is not markdown) | DEGRADES |
| S-3 | Frame summary as extraction from conversation transcript | DEGRADES |

## Install

```bash
claude /plugin install https://github.com/ayushmishra-ti/instruction-validator-plugin.git
```

Or load locally during development:

```bash
claude --plugin-dir ./instruction-validator-plugin
```

## Usage

```
/instruction-validator:validate path/to/instructions.md
```

The plugin will:

1. Read the platform's architecture and rules
2. Scan the instructions for violations
3. Present each violation one at a time with original vs replacement text
4. Ask you to accept or reject each fix
5. Apply accepted fixes via a deterministic Python script (the LLM never edits the file)

### Interactive accept/reject flow

Each violation is shown with the exact original text and suggested replacement:

![Interactive validation flow](docs/image.png)

When you accept a fix, Claude Code runs the bundled Python script which does an exact string replacement — nothing more, nothing less:

![Python script execution](docs/bash.png)

After all violations are reviewed, you get a summary of what was accepted and rejected.

## How fixes are applied safely

The LLM identifies violations and generates replacement text. But the LLM **never edits the instructions file directly**. Instead:

1. LLM outputs a `violations.json` with exact `original` and `replacement` strings
2. You review each one and say yes/no
3. A Python script (`scripts/apply-fix.py`) does `str.replace(original, replacement, 1)` — deterministic, no AI involved
4. If the original text isn't found exactly in the file, the script skips it and reports an error

This guarantees that legal terminology, section ordering, and domain-specific content are never accidentally modified.

## What it preserves (never flags)

- Conditional branching logic ("If YES, skip to Section X")
- Domain-specific legal terminology
- Section ordering and headings
- Entity names, dollar thresholds, clause names
- Any existing correct usage of `analysis_and_findings`

These are listed in the "Do Not Change" section of `rules.md`.

## Plugin structure

```
instruction-validator-plugin/
  .claude-plugin/
    plugin.json                    ← Plugin manifest
  skills/
    validate/
      SKILL.md                     ← Skill definition with interactive flow
      reference/
        rules.md                   ← Authoring contract (10 rules)
        system-context.md          ← Platform architecture description
      scripts/
        apply-fix.py               ← Deterministic fix applier
  docs/
    image.png                      ← Screenshot: violation display
    bash.png                       ← Screenshot: script execution
```

## Known limitations

- **Same-rule violations are presented individually.** If S-1 (ALL CAPS) fires 5 times for different headings, you'll be asked 5 times. A future improvement could group violations by rule and let you accept all at once.
- **The `original` text must match the file exactly.** If the LLM slightly misquotes the original text, the Python script will skip that fix. Re-running the validation usually fixes this.
- **No undo.** Once a fix is applied, it's applied. Use version control (`git diff` to review, `git checkout` to revert).

## Updating rules

Edit `skills/validate/reference/rules.md` to add, modify, or remove rules. The format for each rule:

```markdown
### IR-N — Rule Name `BREAKS/DEGRADES`

Description of the constraint.

**Violation pattern:** What to look for in the instructions.

**Example violation:**
> "quoted text that violates this rule"

**What the instruction should say instead:**
> "corrected version"
```

No code changes needed. The LLM reads `rules.md` at runtime.
