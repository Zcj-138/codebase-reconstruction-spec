# Core Workflows

## Workflow Inventory

| Workflow ID | Trigger | Outcome | Diagram | Status |
|---|---|---|---|---|

### WORKFLOW-001 — `<name>`

#### Narrative

`actor/event → entry → validation → authorization → application service → domain logic → data → external system → state update → result → presentation`

#### Participants

| Participant | Path/runtime | Role | Evidence |
|---|---|---|---|

#### Inputs and Outputs

| Direction | Contract | Required/optional | Validation | Evidence |
|---|---|---|---|---|

#### Failure Points

| Stage | Failure | Handling | Retry/timeout | User/system outcome | Evidence |
|---|---|---|---|---|---|

#### Sequence Diagram

See `diagrams/workflows/<workflow-id>.mmd`.

## Evidence

Evidence:
- `<entry/registration>`
- `<implementation/outcome>`
- Confidence: `<High/Medium/Low>`
