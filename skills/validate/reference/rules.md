# Authoring Contract: Rules for Interactive Review Instructions

These rules define what the platform can and cannot do. Instructions that violate these rules will conflict with the system's built-in behavior at runtime.

## Do Not Change

The following patterns should NOT be flagged as violations, even if they look unusual:

- **Conditional/branching language** — "If the user says X, move to Y", "If YES proceed, if NO skip". The LLM handles these naturally through reasoning. Do not flag them.
- **Optional section patterns** — Sections the LLM is expected to skip based on context. Leave them as-is.
- **Domain-specific terminology** — Legal terms, entity names, clause names, dollar thresholds. Never flag these.
- **The author's section ordering and headings** — Do not flag the structure or sequence of sections.
- **Existing correct usage of analysis_and_findings** — If the instructions already correctly describe what to present before a question, do not flag it.

---

## Interactive Review Rules

### IR-1 — No custom JSON fields `BREAKS`

The response schema has exactly three fields: `analysis_and_findings`, `question`, `suggested_answers`. No other fields exist.

Instructions that define risk level, recommendations, amendment language, or any other content as a separate output are targeting a field that does not exist. The content will be discarded or produce malformed output.

**Violation pattern:** Any instruction that presents risk level as a separate output line, or defines fields like "Risk Rating:", "Recommendations:", "Amendment Language:" as distinct outputs.

**Example violation:**
> "Present findings and Risk Level (LOW/MEDIUM/HIGH) to the user, then ask: Do you agree?"

**What the instruction should say instead:**
> "In your analysis_and_findings, present your findings and include your risk assessment — state HIGH, MEDIUM, or LOW with a one-sentence rationale. Then ask the user whether they agree."

---

### IR-2 — No cross-phase output `BREAKS`

The `plan_question` node (interview phase) and `generate_summary` node (summary phase) are completely isolated. The interview agent cannot pass structured data to the summary agent. The summary agent reads only the raw conversation transcript.

**Violation pattern:** Any instruction that asks the interview phase to produce summary content: "generate amendment language in the recommendations section", "include in the final report", "add to the running summary", "compile for the report", "store responses for the summary."

**Example violation:**
> "If the insurance clause is missing, automatically generate amendment language in the recommendations section."

**What should happen:** This content belongs in the Summary Instructions, not the Interactive Review Instructions. The summary agent will extract what it needs from the conversation transcript.

---

### IR-3 — No UI control instructions `BREAKS`

The agent is a text-only conversation engine. It cannot enable or disable input fields, render dropdowns, show radio buttons, or restrict input types. All user input is always free text.

**Violation pattern:** "allow free text input", "present as radio buttons", "show as dropdown", "disable submit until", "display inline options", checkbox characters (☐, ☑).

**Example violation:**
> "If the user disagrees, allow a free text input describing how they would like the provision changed."

**Why this is wrong:** "Allow free text input" implies the default is NOT free text — but it always is. This instruction is meaningless and misleading.

---

### IR-4 — No cross-turn state accumulation `BREAKS`

Between turns, the agent has only the raw conversation transcript in its checkpoint. There is no structured running list, accumulator, register, or cross-turn memory.

**Violation pattern:** "maintain a running list of identified risks", "track items needing follow-up", "build the analysis as you go", "accumulate extracted clauses", "keep a log of", "store all responses", "add to the deviation register."

**Example violation:**
> "Maintain a running list of all HIGH risk provisions identified so far."

**Why this is wrong:** The agent re-reads the full conversation from scratch every turn. There is no persistent structured state. The summary agent will extract high-risk items from the transcript when generating the summary.

---

### IR-5 — One question per turn `DEGRADES`

The schema has exactly one `question` field. The agent produces exactly one response per user message. Instructions that chain multiple sequential operations in a single section (extract → apply criteria → present findings → ask question) will be compressed into one response. The result is an overloaded `analysis_and_findings` and a weak or overstuffed `question`.

**Violation pattern:** Numbered step sequences within a single section: "Step 1: Extract. Step 2: Compare. Step 3: Present. Step 4: Ask." or "AI Action: 1. Extract all party names. 2. Apply risk ranking. 3. Present findings. 4. Ask user."

**Example violation:**
> "1. Extract all party names and roles. 2. Apply risk ranking criteria. 3. Present findings with risk level. 4. Ask: 'Do you agree with this identification?'"

**What the instruction should say instead:**
> "Identify all party names and their roles from the document. In your analysis_and_findings, present what you found and assess whether the role definitions create any risk. Then ask the user whether they agree with the identified parties and roles."

---

### IR-6 — suggested_answers compliance `DEGRADES`

The system prompt already defines strict rules for suggested_answers. Instructions that specify suggested answers must not conflict with these rules.

**Violation patterns:**
- More than 3 options
- Vague placeholders: "Other", "Something else", "I'll provide this later"
- Duplicate meanings across options
- Options that are not immediately submittable as-is

**Example violation:**
> "Suggested answers: Yes / No / Other"

**Why "Other" is wrong:** "Other" is not a submittable response — the user would still need to type what "other" means. It should be removed entirely.

---

### IR-7 — No role redefinition `DEGRADES`

The system prompt already defines: "You are legal intake specialist working for intake system: {intakeSystemName}." Instructions that open with "You are a [specific role]..." or "Act as a [role]..." create a second competing role definition.

**Violation pattern:** Any line starting with "You are a...", "You are an...", "Act as a...", "Your role is to..."

**Example violation:**
> "You are a contract reviewer specializing in software development agreements. Your role is to..."

**Why this is wrong:** The LLM receives two role definitions and tries to blend them, producing an inconsistent persona. The system handles the role assignment.

---

### IR-8 — No "PHASE" labels `BREAKS`

The system uses `phase` as an internal state variable with reserved values: `init`, `interview`, `feedback`, `summary`, `done`. When instructions use "PHASE 1", "PHASE 2", or "Phase A" as section labels, the LLM can conflate instruction-level stages with the system's internal routing state.

**Violation pattern:** "PHASE 1:", "PHASE 2:", "Phase A:", "Phase B:" used as section headings or labels.

**Example violation:**
> "PHASE 1: Collect basic information. PHASE 2: Deep dive on risk clauses."

**What the instruction should say instead:**
> "Stage 1: Collect basic information. Stage 2: Deep dive on risk clauses."

Replace "Phase" with "Stage", "Section", or "Step".

---

## Summary Instruction Rules

### S-1 — Markdown format required, ALL CAPS is not markdown `DEGRADES`

The system renders the summary as markdown. ALL CAPS is a plain-text styling convention that produces inconsistent visual output in a markdown renderer.

**Violation pattern:** "IMPORTANT:", "NOTE:", "CRITICAL:", "HIGH RISK", "RECOMMENDATION:" in ALL CAPS.

**What the instruction should say instead:**

| Original | Markdown replacement |
|---|---|
| `IMPORTANT:` | `**Important:**` |
| `NOTE:` | `> Note:` |
| `CRITICAL:` | `**Critical:**` |
| `HIGH RISK` | `**High Risk**` |

---

### S-3 — Frame as extraction from conversation transcript `DEGRADES`

The summary agent reads only the raw conversation transcript. It has no access to structured data from the interview phase.

**Violation pattern:** "use the gathered data", "compile from collected answers", "as recorded during the interview", "from the running report", "based on accumulated responses."

**What the instruction should say instead:**

| Original | Replacement |
|---|---|
| "use the gathered data" | "extract from the conversation" |
| "compile from collected answers" | "based on what was discussed" |
| "as recorded during the interview" | "as described by the user during the review" |
| "from the running report" | "from the conversation transcript" |
