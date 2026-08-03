# Data Model

## Entities

### DATA-001 — `<table/collection/entity>`

| Field | Type | Nullable | Default | PK/FK/unique/index | Enum/check | Evidence |
|---|---|---|---|---|---|---|

- Relationships and cascade behavior: `<details>`
- Soft delete and timestamps: `<details>`
- Migrations: `<paths/order>`
- Readers and writers: `<modules>`
- Lifecycle/retention: `<details or [UNKNOWN]>`

## Relationships

<Describe verified cardinality, ownership, and transaction boundaries.>

## ER Diagram

See `diagrams/data-model.mmd`.

## Evidence

Evidence:
- `<migration/schema/entity file>`
- Symbol: `<entity/model>`
- Lines: `<range>`
- Confidence: `<High/Medium/Low>`
