# System Context: Legal Intake Interactive Review Agent

## Architecture

The interactive review agent is a LangGraph state machine with two main runtime nodes that execute on every user message:

```
User sends message
  → assess node:        Reads full instructions + full conversation history.
                         Returns { continue: true/false }.
                         Decides: "Have all required topics been covered?"

  → plan_question node:  Reads full instructions + full conversation history.
                         Returns one JSON response (see schema below).
                         Decides: "What is the next question to ask?"
```

These two nodes make **independent LLM calls**. They do not share state beyond the conversation transcript. They can disagree.

After the interview, two more phases run sequentially:
- `request_feedback` — asks the user if they have anything to add
- `generate_summary` — reads only the raw conversation transcript + summary instructions, produces a markdown report

## Agent State

```typescript
type Phase = "init" | "interview" | "feedback" | "summary" | "done";

interface AgentStateType {
  messages: BaseMessage[];  // full conversation history
  runId: string;            // current turn ID
  phase: Phase;             // internal routing state
}
```

No other state exists. No structured data, no running lists, no section trackers.

## plan_question Response Schema (FIXED — cannot be extended)

```json
{
  "message_type": "question",
  "message": {
    "analysis_and_findings": "Your analysis and findings from the document(s) and/or previous user responses.",
    "question": "The next question to ask the user, based on the instructions.",
    "suggested_answers": ["Option 1", "Option 2"]
  }
}
```

Only these three fields exist: `analysis_and_findings`, `question`, `suggested_answers`.
Any other field (risk_level, recommendations, amendment_language, etc.) does not exist in the schema and will be discarded or cause malformed output.

## System-Defined Role (already in the prompt)

The system prompt already defines:
> "You are legal intake specialist working for intake system: {intakeSystemName}."

Instructions should not redefine this role.

## assess Node Behavior

The assess node prompt says:
> "Determine if all required questions from the instructions have been asked or not based on conversation history. If all questions have been asked, return continue as false."

It has no concept of:
- Intentionally skipped sections
- Optional branches
- Whether a section is "done" when the user disagreed

It reads the instructions, reads the history, and returns `{ continue: true/false }`.

## generate_summary Node Behavior

The summary node receives:
- Summary instructions (separate from interactive review instructions)
- The full conversation transcript

It does NOT receive:
- Any structured data from the interview phase
- Any "running list" or "accumulated report"
- Any output from plan_question

The summary agent must reconstruct everything from the raw conversation.

## suggested_answers Rules (already in the system prompt)

The system prompt already defines these rules:
- Typically 1-2 options, rarely more than 3
- Each must be DISTINCT and meaningfully different
- Each must be a complete, final response (immediately submittable)
- Do NOT invent options requiring user-specific knowledge
- Do NOT create redundant options
- No vague placeholders: "Something else", "Other", "Maybe"

## Internal Phase Variable

`phase` is a reserved internal state variable with these values:
`"init"` | `"interview"` | `"feedback"` | `"summary"` | `"done"`

Instructions should not use "PHASE" as a section label — it can be conflated with this internal routing state.

## UI Capabilities

The agent is a text-based chat interface. The user sends free-text messages and receives JSON responses rendered in a chat UI.

The only UI enhancement: `suggested_answers` render as clickable buttons the user can tap instead of typing.

There are no checkboxes, radio buttons, dropdowns, mode switches, or input restrictions. All user input is always free text.
