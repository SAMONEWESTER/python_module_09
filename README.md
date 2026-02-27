# 🌌 Cosmic Data — Pydantic Models & Validation

> *"Bad data is worse than no data. At least with no data you know you don't know."*

A three-exercise deep dive into **Pydantic v2** — Python's most powerful data
validation library — through space-themed scenarios. Each exercise introduces
a new layer of validation complexity, building from simple field constraints
all the way to nested model hierarchies with cross-model business rules.

---

## Table of Contents

1. [Why Data Validation Matters](#why-data-validation-matters)
2. [What is Pydantic?](#what-is-pydantic)
3. [Project Structure](#project-structure)
4. [Core Concepts](#core-concepts)
   - [BaseModel](#basemodel)
   - [Field & Constraints](#field--constraints)
   - [Type Coercion](#type-coercion)
   - [ValidationError](#validationerror)
   - [Enums](#enums)
   - [model_validator](#model_validator)
   - [Nested Models](#nested-models)
5. [Exercise 0 — Space Station Data](#exercise-0--space-station-data)
6. [Exercise 1 — Alien Contact Logs](#exercise-1--alien-contact-logs)
7. [Exercise 2 — Space Crew Management](#exercise-2--space-crew-management)
8. [Validation Pipeline — How It All Fits Together](#validation-pipeline--how-it-all-fits-together)
9. [Error Anatomy](#error-anatomy)
10. [Pydantic in the Real World](#pydantic-in-the-real-world)
11. [Quick Reference Cheatsheet](#quick-reference-cheatsheet)
12. [Setup & Running](#setup--running)

---

## Why Data Validation Matters

Imagine you are building an API that receives telemetry from space stations
across the galaxy. A station reports its crew size as `"six"` instead of `6`.
Or its power level as `150.0` when the maximum is `100.0`. Or someone sends
a `None` where a `datetime` is expected.

Without validation, your code either crashes with a cryptic `AttributeError`
somewhere deep in your logic, silently stores garbage data, or — worst of all
— makes wrong decisions based on corrupted input.

**Data validation is the contract between the outside world and your code.**
It says: *"I will not process anything that doesn't meet these exact
specifications, and if you send me something wrong, I will tell you exactly
what and why."*

```
Without validation          With Pydantic
─────────────────────       ──────────────────────────────────────
Raw data  ──────────►  💥   Raw data  ──► Pydantic ──► Clean data
                            (wrong)           │
                                              ▼
                                       ValidationError
                                    (exact field, exact reason)
```

---

## What is Pydantic?

Pydantic is a Python library that lets you define **data schemas as Python
classes**. You declare what shape your data should have — types, ranges,
lengths, patterns, custom rules — and Pydantic enforces all of it
automatically every time you create an instance.

It is the backbone of **FastAPI** (the most popular Python API framework),
used by companies like Uber, Microsoft, and Netflix for data validation in
production systems.

### Pydantic v1 vs v2

This project uses **Pydantic v2** (released 2023), which is a complete
rewrite with significant API changes. The most important one for this project:

| v1 (deprecated)         | v2 (current)                              |
|-------------------------|-------------------------------------------|
| `@validator`            | `@field_validator` or `@model_validator`  |
| `@root_validator`       | `@model_validator(mode='before'/'after')` |
| `class Config:`         | `model_config = ConfigDict(...)`          |

**Never use `@validator` in new code.** It still works in v2 but triggers
deprecation warnings and will be removed.

---

## Project Structure

```
cosmic-data/
│
├── ex0/
│   └── space_station.py      # BaseModel + Field constraints + coercion
│
├── ex1/
│   └── alien_contact.py      # Enums + @model_validator cross-field rules
│
├── ex2/
│   └── space_crew.py         # Nested models + list validation + complex rules
│
└── README.md                 # This file
```

---

## Core Concepts

### BaseModel

Every Pydantic model inherits from `BaseModel`. This single line of
inheritance gives your class automatic validation, serialisation,
type coercion, and schema generation.

```python
from pydantic import BaseModel

class SpaceStation(BaseModel):
    name: str
    crew_size: int
```

That's it. `SpaceStation(name="ISS", crew_size=6)` now validates types
automatically. `SpaceStation(name="ISS", crew_size="hello")` raises a
`ValidationError`.

**Why not just use a dataclass or a plain class?**

```
Plain class         Dataclass           Pydantic BaseModel
───────────         ─────────           ──────────────────
No validation       No validation       Full validation
No coercion         No coercion         Automatic coercion
No serialisation    Limited             .model_dump() / .model_dump_json()
No schema           No schema           .model_json_schema()
```

---

### Field & Constraints

`Field(...)` is how you add rules beyond just the type. The `...` (Ellipsis)
means the field is **required** — no default value.

```python
from pydantic import Field

class SpaceStation(BaseModel):
    station_id: str   = Field(min_length=3, max_length=10)
    crew_size:  int   = Field(ge=1, le=20)
    power_level: float = Field(ge=0.0, le=100.0)
    is_operational: bool = Field(default=True)
    notes: Optional[str] = Field(default=None, max_length=200)
```

**Numeric constraint operators** — memorise these four:

| Operator | Meaning               | Example         |
|----------|-----------------------|-----------------|
| `ge`     | greater than or equal | `ge=1` → ≥ 1   |
| `gt`     | strictly greater than | `gt=0` → > 0   |
| `le`     | less than or equal    | `le=100` → ≤ 100|
| `lt`     | strictly less than    | `lt=1440` → < 1440 |

**String constraint operators:**

| Operator     | Meaning                   |
|--------------|---------------------------|
| `min_length` | Minimum character count   |
| `max_length` | Maximum character count   |
| `pattern`    | Regex pattern to match    |

---

### Type Coercion

One of Pydantic's most powerful (and sometimes surprising) features.
When the incoming data is a compatible type, Pydantic **converts it
automatically** instead of rejecting it.

```python
station = SpaceStation(
    last_maintenance="2024-03-15T08:00:00",  # string
    #                 ^^^^^^^^^^^^^^^^^^^
    #                 Pydantic converts this to:
    #                 datetime(2024, 3, 15, 8, 0, 0)
)

print(type(station.last_maintenance))  # <class 'datetime.datetime'>
```

This is incredibly useful when receiving JSON data from APIs — JSON has
no native datetime type, so everything arrives as a string. Pydantic
handles the conversion so you don't have to.

**What coerces and what doesn't:**

```
"2024-01-15T10:30:00"  ──► datetime  ✅  (ISO 8601 string)
"hello"                ──► datetime  ❌  ValidationError
"42"                   ──► int       ✅  (numeric string)
"42.5"                 ──► int       ❌  ValidationError (not an integer)
1                      ──► bool      ✅  (1 → True, 0 → False)
"true"                 ──► bool      ✅  (case-insensitive)
```

---

### ValidationError

When validation fails, Pydantic raises a `ValidationError`. The key thing
is that **Pydantic collects ALL errors in a single pass** — it doesn't stop
at the first problem.

```python
from pydantic import ValidationError

try:
    SpaceStation(station_id="X", crew_size=50, power_level=150.0, ...)
except ValidationError as exc:
    print(exc.error_count())   # 3
    for err in exc.errors():
        print(err["loc"])      # which field(s)
        print(err["msg"])      # what went wrong
        print(err["type"])     # machine-readable error type
```

Each error dict contains:
- `loc` — a **tuple** showing the path to the broken field.
  - Simple field: `('crew_size',)`
  - Nested model: `('crew', 2, 'age')` — crew list, index 2, field age
  - Model rule: `()` — empty tuple, error is on the whole model
- `msg` — human-readable description
- `type` — machine code like `'less_than_equal'`, `'string_too_short'`

---

### Enums

An `Enum` restricts a field to a fixed set of allowed values. Any value
not in the enum causes a `ValidationError` at the **field level**, before
any custom validators run.

```python
from enum import Enum

class ContactType(str, Enum):
    radio      = "radio"
    visual     = "visual"
    physical   = "physical"
    telepathic = "telepathic"
```

**Why `str, Enum` and not just `Enum`?**

Inheriting from `str` makes the enum values behave as plain strings for
serialisation. Without it, `contact.contact_type` would print as
`<ContactType.radio: 'radio'>` instead of `"radio"`. Pydantic v2 expects
this pattern for all string-based enums.

```python
# With `str, Enum`:
contact.contact_type         # ContactType.radio
contact.contact_type.value   # "radio"
str(contact.contact_type)    # "radio"

# In JSON output:  {"contact_type": "radio"}  ✅
# Without str:     {"contact_type": "ContactType.radio"}  ❌
```

---

### model_validator

`@model_validator(mode='after')` is a method decorator that runs
**after all individual fields have been validated**. At that point,
`self` is a fully populated model instance — every field has its
correct Python type — so you can safely compare any combination of
fields.

```python
from pydantic import model_validator

class AlienContact(BaseModel):
    contact_type: ContactType
    witness_count: int = Field(ge=1, le=100)

    @model_validator(mode='after')
    def check_telepathic_witnesses(self) -> 'AlienContact':
        if (
            self.contact_type == ContactType.telepathic
            and self.witness_count < 3
        ):
            raise ValueError(
                "Telepathic contact requires at least 3 witnesses"
            )
        return self  # ← ALWAYS return self
```

**The golden rule: always `return self`.**
Forgetting it causes the model instantiation to return `None` silently.
No error, no crash — just a `None` where your model should be. This is
one of the most common Pydantic v2 bugs.

**`mode='before'` vs `mode='after'`:**

| Mode      | When it runs                         | `self` contains            |
|-----------|--------------------------------------|----------------------------|
| `'before'`| Before field validation              | Raw input (dicts, strings) |
| `'after'` | After all fields are validated       | Fully typed Python objects |

For business logic that compares field values, always use `mode='after'`.

---

### Nested Models

The most powerful Pydantic pattern. You use one model as the type
annotation inside another — Pydantic validates the nested model
completely before the outer model's validator runs.

```python
class CrewMember(BaseModel):
    name: str
    age: int = Field(ge=18, le=80)
    rank: Rank

class SpaceMission(BaseModel):
    crew: list[CrewMember]   # Each member fully validated
    duration_days: int

    @model_validator(mode='after')
    def check_crew_rules(self) -> 'SpaceMission':
        # self.crew is a list of fully-validated CrewMember instances
        has_commander = any(
            m.rank == Rank.commander for m in self.crew
        )
        ...
        return self
```

When a nested field fails, the error path becomes a 3-tuple:
`('crew', 1, 'age')` — "in the `crew` list, at index `1`, the field
`age` failed". This gives you precise surgical debugging information.

---

## Exercise 0 — Space Station Data

**File:** `ex0/space_station.py`
**Concepts:** `BaseModel`, `Field`, type coercion, `ValidationError`

### What it builds

A `SpaceStation` model that validates incoming telemetry reports from
stations across the Cosmic Data Observatory network.

### The model

```python
class SpaceStation(BaseModel):
    station_id:       str            # 3-10 chars
    name:             str            # 1-50 chars
    crew_size:        int            # 1-20 people
    power_level:      float          # 0.0-100.0 %
    oxygen_level:     float          # 0.0-100.0 %
    last_maintenance: datetime       # auto-coerced from ISO string
    is_operational:   bool = True    # defaults to True
    notes:            Optional[str]  # max 200 chars, can be None
```

### Validation flow

```mermaid
flowchart TD
    A[Raw input data] --> B{Type check each field}
    B -->|station_id: 'X'| C[❌ min_length=3 violation]
    B -->|crew_size: 50| D[❌ le=20 violation]
    B -->|power_level: 150.0| E[❌ le=100.0 violation]
    B -->|last_maintenance: '2024-01-15T...'| F[✅ coerced to datetime]
    C --> G[All errors collected]
    D --> G
    E --> G
    F --> G
    G --> H[Single ValidationError raised\nwith ALL 3 errors inside]
```

### Key lesson: all errors at once

Pydantic never stops at the first error. It scans every field, collects
every violation, and raises one `ValidationError` containing them all.
This is far more useful than crashing on the first problem — you can fix
everything in one go rather than playing whack-a-mole.

```python
try:
    SpaceStation(station_id="X", crew_size=50, power_level=150.0, ...)
except ValidationError as exc:
    print(exc.error_count())  # → 3
```

### Scenarios demonstrated

| Scenario | Input | What it shows |
|----------|-------|---------------|
| 1 | Valid ISS data | Successful instantiation, all fields accessible |
| 2 | String datetime | Coercion: `"2024-06-21T14:30:00"` → `datetime(2024, 6, 21, 14, 30)` |
| 3 | `station_id="X"`, `crew_size=50`, `power_level=150.0` | All 3 errors caught in one pass |

---

## Exercise 1 — Alien Contact Logs

**File:** `ex1/alien_contact.py`
**Concepts:** `Enum`, `@model_validator(mode='after')`, cross-field rules

### What it builds

An `AlienContact` model with a `ContactType` enum and four business
rules that can only be enforced by looking at multiple fields together.

### The validation architecture

```mermaid
flowchart TD
    A[Raw contact report] --> B[Field-level validation]
    B --> C{contact_type valid enum?}
    C -->|'dream'| D[❌ STOP: not in ContactType\nmodel_validator never runs]
    C -->|'radio'| E[All other field constraints]
    E --> F{All fields pass?}
    F -->|No| G[❌ ValidationError\nfield-level errors]
    F -->|Yes| H[@model_validator runs]
    H --> I{Rule 1: ID starts with AC?}
    I -->|No| J[❌ ValueError]
    I -->|Yes| K{Rule 2: physical → verified?}
    K -->|Fail| L[❌ ValueError]
    K -->|Pass| M{Rule 3: telepathic → 3+ witnesses?}
    M -->|Fail| N[❌ ValueError]
    M -->|Pass| O{Rule 4: signal > 7.0 → message?}
    O -->|Fail| P[❌ ValueError]
    O -->|Pass| Q[✅ return self\nValid AlienContact]
```

### Why the enum rejection is significant

When `contact_type="dream"` is passed, Pydantic rejects it at the
**field level** before `@model_validator` even runs. The error `loc`
will be `('contact_type',)` — a single-field error. This is faster and
clearer than catching it inside the validator, and it means your
validator can assume `self.contact_type` is always a valid `ContactType`
value.

### The cross-field rules

```
Rule 1: contact_id must start with "AC"
        → Checked here because Field has no startswith constraint

Rule 2: physical + is_verified=False  →  REJECT
        → Needs both contact_type AND is_verified to evaluate

Rule 3: telepathic + witness_count < 3  →  REJECT
        → witness_count=1 passes Field(ge=1) just fine
          Only the model_validator knows telepathic needs 3+

Rule 4: signal_strength > 7.0 + message_received=None  →  REJECT
        → Neither field is invalid alone; together they are incomplete
```

### The empty `loc` tuple

Model-level validation errors have `loc = ()` — an empty tuple. This
is how you distinguish them from field errors in your error handler:

```python
for err in error.errors():
    if not err["loc"]:
        print("Model rule failed:", err["msg"])
    else:
        print(f"Field {err['loc']} failed:", err["msg"])
```

### Scenarios demonstrated

| Scenario | Trigger | Error type | `loc` |
|----------|---------|------------|-------|
| 1 | All rules pass | — | — |
| 2 | `contact_type="dream"` | Field (enum) | `('contact_type',)` |
| 3 | `physical` + unverified | Model rule | `()` |
| 4 | `telepathic` + 1 witness | Model rule | `()` |

---

## Exercise 2 — Space Crew Management

**File:** `ex2/space_crew.py`
**Concepts:** nested models, `list[Model]`, multi-level validation, complex rules

### What it builds

Two models: `CrewMember` (individual astronaut) and `SpaceMission`
(mission containing a list of crew members). The mission validator can
inspect the entire crew roster after each member is individually validated.

### The nested validation order

```mermaid
sequenceDiagram
    participant Input as Raw Input
    participant PM as Pydantic Machine
    participant CM as CrewMember validator
    participant SM as SpaceMission validator

    Input->>PM: SpaceMission({crew: [m1, m2, m3], ...})
    PM->>CM: Validate m1 (field constraints)
    CM-->>PM: ✅ m1 valid
    PM->>CM: Validate m2 (field constraints)
    CM-->>PM: ✅ m2 valid
    PM->>CM: Validate m3 (field constraints)
    CM-->>PM: ❌ m3.age=200 violates le=80
    PM-->>Input: ValidationError: crew[2].age too large
    Note over PM,SM: model_validator NEVER runs if any crew member fails

    Input->>PM: SpaceMission({crew: [valid1, valid2, valid3], ...})
    PM->>CM: Validate all 3 members
    CM-->>PM: ✅ All valid
    PM->>SM: @model_validator(mode='after')
    SM->>SM: Rule 1: mission_id starts with M?
    SM->>SM: Rule 2: has commander or captain?
    SM->>SM: Rule 3: long mission experience check
    SM->>SM: Rule 4: all crew active?
    SM-->>PM: ✅ return self
    PM-->>Input: Valid SpaceMission
```

### The error path difference

This is the most important concept to understand and explain in your eval:

```
Exercise 0/1:  error in ('crew_size',)
               └── 1 element: the field name

Exercise 2:    error in ('crew', 2, 'age')
               └── 3 elements:
                   [0] 'crew'  → the field on SpaceMission
                   [1] 2       → index in the list (0-based)
                   [2] 'age'   → the field on CrewMember that failed
```

### The mission validation rules

```mermaid
flowchart LR
    A[All crew validated ✅] --> B[model_validator runs]
    B --> C{mission_id\nstarts with M?}
    C -->|No| C1[❌ ID prefix error]
    C -->|Yes| D{At least one\ncommander or captain?}
    D -->|No| D1[❌ No command structure]
    D -->|Yes| E{duration > 365 days?}
    E -->|No| G[✅ Skip experience check]
    E -->|Yes| F{≥50% crew have\n5+ years exp?}
    F -->|No| F1[❌ Inexperienced for long mission]
    F -->|Yes| G
    G --> H{All crew\nis_active=True?}
    H -->|No| H1[❌ Inactive member on roster]
    H -->|Yes| I[✅ return self\nValid SpaceMission]
```

### Why integer arithmetic for the percentage check

```python
# ❌ Float division - subtle bugs possible
if experienced / total < 0.5:

# ✅ Integer arithmetic - always exact
if experienced * 2 < total:
```

`1 / 3 = 0.3333...` — floating point can produce surprising results when
compared to `0.5`. `1 * 2 < 3` is `2 < 3` which is always exactly
correct. This is a small but real engineering detail worth knowing.

### Scenarios demonstrated

| Scenario | Trigger | Validator that catches it |
|----------|---------|--------------------------|
| 1 | Valid 900-day Mars mission | — (all pass) |
| 2 | `crew[1].age = 200` | `CrewMember` field (le=80) |
| 3 | No commander or captain | `SpaceMission` model_validator |
| 4 | 600 days, 1/3 experienced | `SpaceMission` model_validator |

---

## Validation Pipeline — How It All Fits Together

Across all three exercises, here is the complete mental model of how
Pydantic processes any input:

```mermaid
flowchart TD
    A[Raw data arrives\ne.g. from API / JSON / user input] --> B

    subgraph B [Stage 1: Type Coercion]
        B1[Try to convert each value\nto its declared Python type]
        B2[str → datetime ✅\nstr → int if numeric ✅\nstr → bool if 'true'/'false' ✅\nincompatible types ❌]
    end

    B --> C

    subgraph C [Stage 2: Field Constraints]
        C1[Apply Field rules\nge / le / gt / lt\nmin_length / max_length\nEnum membership]
        C2[ALL errors collected\nno early stopping]
    end

    C --> D{Any field errors?}
    D -->|Yes| E[❌ ValidationError raised\nwith all field errors]
    D -->|No| F

    subgraph F [Stage 3: Nested Models]
        F1[For each nested model field\nrepeat the entire pipeline\nrecursively]
        F2[Error paths get longer:\n'crew' → 'crew.2' → 'crew.2.age']
    end

    F --> G{Any nested errors?}
    G -->|Yes| H[❌ ValidationError raised\nwith nested error paths]
    G -->|No| I

    subgraph I [Stage 4: model_validator]
        I1["@model_validator(mode='after')\nruns once with fully-typed self"]
        I2[Cross-field business rules\nraise ValueError on failure]
        I3[Must return self]
    end

    I --> J{model_validator passed?}
    J -->|No| K[❌ ValidationError raised\nloc = empty tuple]
    J -->|Yes| L[✅ Valid model instance\nReady to use]
```

---

## Error Anatomy

A single entry from `ValidationError.errors()` is a dictionary. Here is
every key and what it contains:

```python
{
    "type":    "less_than_equal",          # machine-readable error code
    "loc":     ("crew_size",),             # path to the broken field
    "msg":     "Input should be less than or equal to 20",  # human text
    "input":   50,                         # the value that was rejected
    "ctx":     {"le": 20},                 # context (the constraint value)
    "url":     "https://errors.pydantic.dev/2.x/v/less_than_equal"
}
```

### Common error types

| `type` string         | What triggered it                     |
|-----------------------|---------------------------------------|
| `string_too_short`    | `min_length` violated                 |
| `string_too_long`     | `max_length` violated                 |
| `less_than_equal`     | `le` violated                         |
| `greater_than_equal`  | `ge` violated                         |
| `enum`                | Value not in enum                     |
| `datetime_parsing`    | String couldn't be parsed as datetime |
| `missing`             | Required field not provided           |
| `value_error`         | `raise ValueError(...)` in validator  |

### Reading nested error paths

```
()                      →  model_validator raised ValueError
('crew_size',)          →  field on the top-level model
('crew', 0, 'age')      →  crew list, first member, age field
('crew', 2, 'rank')     →  crew list, third member, rank field
```

---

## Pydantic in the Real World

Everything you learned here directly applies to production engineering:

### FastAPI integration

FastAPI uses Pydantic models as request and response bodies. Every
incoming HTTP request is automatically validated — if a client sends
wrong data, FastAPI returns a `422 Unprocessable Entity` with Pydantic's
exact error messages. You write zero validation code yourself.

```python
from fastapi import FastAPI
app = FastAPI()

@app.post("/stations/")
def create_station(station: SpaceStation):
    # If we reach here, station is 100% valid
    # FastAPI handled all validation automatically
    return station.model_dump()
```

### Settings management

Pydantic's `BaseSettings` (in `pydantic-settings`) validates your
environment variables with the same system you used for data models.
This is exactly what Exercise 2 in Module 08 (the `oracle.py`) was
doing manually — Pydantic can do it automatically.

```python
from pydantic_settings import BaseSettings

class AppSettings(BaseSettings):
    database_url: str          # required, fails if missing
    log_level: str = "INFO"    # optional with default
    max_crew: int = Field(ge=1, le=20)

    class Config:
        env_file = ".env"

settings = AppSettings()  # reads from env + .env, validates everything
```

### Data pipelines

When processing CSV/JSON files, wrap every row in a Pydantic model.
Invalid rows raise `ValidationError` which you can catch, log, and skip
rather than crashing the entire pipeline. Your downstream code only ever
sees clean, typed data.

```python
valid_stations = []
errors = []

for row in raw_csv_data:
    try:
        valid_stations.append(SpaceStation(**row))
    except ValidationError as e:
        errors.append({"row": row, "errors": e.errors()})

# valid_stations: guaranteed clean
# errors: full audit log of what was rejected and why
```

---

## Quick Reference Cheatsheet

```python
# ── Imports ────────────────────────────────────────────────────────────
from pydantic import BaseModel, Field, ValidationError, model_validator
from enum import Enum
from typing import Optional
from datetime import datetime

# ── Basic model ────────────────────────────────────────────────────────
class MyModel(BaseModel):
    required_str:  str            = Field(min_length=3, max_length=50)
    required_int:  int            = Field(ge=1, le=100)
    required_float: float         = Field(ge=0.0, le=1.0)
    optional_str:  Optional[str]  = Field(default=None, max_length=200)
    bool_default:  bool           = Field(default=True)
    timestamp:     datetime       # ISO strings auto-coerced

# ── Enum ───────────────────────────────────────────────────────────────
class Status(str, Enum):
    active   = "active"
    inactive = "inactive"

# ── Cross-field validator ──────────────────────────────────────────────
class MyModel(BaseModel):
    status: Status
    notes: Optional[str] = None

    @model_validator(mode='after')
    def check_rules(self) -> 'MyModel':
        if self.status == Status.inactive and not self.notes:
            raise ValueError("Inactive items require notes")
        return self  # ← never forget this

# ── Nested model ───────────────────────────────────────────────────────
class Child(BaseModel):
    value: int = Field(ge=0)

class Parent(BaseModel):
    children: list[Child] = Field(min_length=1, max_length=10)

# ── Error handling ─────────────────────────────────────────────────────
try:
    obj = MyModel(...)
except ValidationError as exc:
    print(exc.error_count())       # total number of errors
    for err in exc.errors():
        print(err["loc"])          # ('field_name',) or ('list', 2, 'field')
        print(err["msg"])          # human-readable message
        print(err["type"])         # machine-readable error code
        print(err["input"])        # the value that was rejected

# ── Serialisation ──────────────────────────────────────────────────────
obj.model_dump()                   # → Python dict
obj.model_dump_json()              # → JSON string
obj.model_dump(exclude={"notes"})  # → dict without 'notes' field
MyModel.model_json_schema()        # → JSON Schema dict
```

---

## Setup & Running

### Prerequisites

- Python 3.10 or later
- A virtual environment (recommended)

### Installation

```bash
# Create and activate virtual environment
python3 -m venv cosmic_env
source cosmic_env/bin/activate     # Unix/macOS
# cosmic_env\Scripts\activate      # Windows

# Install Pydantic
pip install pydantic
```

### Running the exercises

```bash
# Exercise 0 — Space Station Data
cd ex0
python3 space_station.py

# Exercise 1 — Alien Contact Logs
cd ex1
python3 alien_contact.py

# Exercise 2 — Space Crew Management
cd ex2
python3 space_crew.py
```

### Expected output structure

Each script runs multiple scenarios and prints animated, colour-coded
output to the terminal:

- 🟣 **Purple** — section headers and completion messages
- 🟢 **Green** — valid data and successful validations
- 🔴 **Red** — validation errors and failures
- 🟡 **Yellow** — subheaders, warnings, and highlights
- 🩵 **Cyan** — informational data and field values

---

## Concept Progression Summary

```mermaid
graph LR
    EX0["Exercise 0\nSpace Station\n─────────────\n• BaseModel\n• Field constraints\n• Type coercion\n• ValidationError"] 
    -->|adds| EX1["Exercise 1\nAlien Contact\n─────────────\n• str Enum\n• model_validator\n• Cross-field rules\n• Empty loc tuple"]
    -->|adds| EX2["Exercise 2\nSpace Crew\n─────────────\n• Nested models\n• list[Model]\n• Multi-level paths\n• Complex aggregation"]
```

Each exercise is a strict superset of the previous one. By the end of
Exercise 2, you have used every major Pydantic v2 primitive needed to
build production-grade data validation for APIs, pipelines, and services.

---

*Built for Module 09 — Cosmic Data: Discover Pydantic Models & Validation*
