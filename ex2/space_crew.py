"""
space_crew.py - Exercise 2: Space Crew Management.

Demonstrates nested Pydantic models and complex data relationships.
A SpaceMission contains a list of CrewMember models, each validated
individually before mission-level cross-model rules are applied.
"""

from datetime import datetime
from enum import Enum
from time import sleep
from typing import Optional

from pydantic import BaseModel, Field, ValidationError, model_validator

# ---------------------------------------------------------------- ANSI colours
RESET: str = "\033[0m"

TIME: float = 0.005
SLOW_TIME: float = 0.010
TAB_SPACE: int = 24

# ---------------------------------------------------------------- helpers


def convert_color(color: str) -> str:
    """Convert a color name string to its ANSI escape code."""
    color_map: dict[str, str] = {
        "R": "\033[0m",
        "PURPLE": "\033[95m",
        "GREEN": "\033[92m",
        "RED": "\033[91m",
        "BLUE": "\033[94m",
        "YELLOW": "\033[93m",
        "CYAN": "\033[96m",
    }
    return color_map.get(color, RESET)


def print_animation(
    text: str,
    color: Optional[str] = None,
    delay: Optional[float] = None,
    newline: bool = True,
) -> None:
    """
    Print text character-by-character with optional ANSI colour.

    Args:
        text    (str)            : The string to animate.
        color   (str, optional)  : Colour name key or None for default.
        delay   (float, optional): Per-char delay in seconds (default 0.005).
        newline (bool)           : Whether to print a newline at the end.
    """
    actual_delay: float = delay if delay is not None else TIME
    color_code: str = convert_color(color) if color else RESET

    print(color_code, end="")
    for letter in text:
        sleep(actual_delay)
        print(letter, end="", flush=True)

    if newline:
        print(RESET)
    else:
        print(RESET, end="")


def print_section_header(title: str) -> None:
    """Print a prominent purple section divider with a title."""
    divider: str = "─" * 60
    print_animation(f"\n{divider}", "PURPLE", SLOW_TIME)
    print_animation(f"  {title}", "PURPLE", SLOW_TIME)
    print_animation(f"{divider}\n", "PURPLE", SLOW_TIME)


def print_yellowsub(text: str) -> None:
    """Print a yellow subheader followed by a thin divider."""
    divider: str = "─" * 60
    print_animation(f"\n{text}", "YELLOW")
    print_animation(divider, "YELLOW")


def print_kv(key: str, value: str, color: str = "GREEN") -> None:
    """Print a key-value pair with tab-aligned columns."""
    line: str = f"  {key}:\t{value}".expandtabs(TAB_SPACE)
    print_animation(line, color)

# ---------------------------------------------------------------- enum


class Rank(str, Enum):
    """
    Crew member rank hierarchy.

    Inherits from str so values serialise as plain strings.
    The mission validator uses these values to check that at least
    one commander or captain is present in the crew list.
    """

    cadet = "cadet"
    officer = "officer"
    lieutenant = "lieutenant"
    captain = "captain"
    commander = "commander"

# ---------------------------------------------------------------- models


class CrewMember(BaseModel):
    """
    Individual crew member record.

    Validated independently before SpaceMission's model_validator runs.
    If any crew member fails validation, the error path will include
    the list index so you know exactly which member caused the failure.

    For example, if member at index 2 has age=200, the error loc will
    be ('crew', 2, 'age') - field crew, position 2, field age.
    """

    member_id: str = Field(
        min_length=3,
        max_length=10,
        description="Unique member identifier, 3-10 characters",
    )

    name: str = Field(
        min_length=2,
        max_length=50,
        description="Full name, 2-50 characters",
    )

    # rank: restricted to the five Rank enum values
    rank: Rank = Field(
        description="Crew rank - one of the five Rank enum values",
    )

    # age: must be between 18 and 80 - no minors, no extremely elderly
    age: int = Field(
        ge=18,
        le=80,
        description="Age in years, 18-80",
    )

    specialization: str = Field(
        min_length=3,
        max_length=30,
        description="Area of expertise, 3-30 characters",
    )

    # years_experience: 0 is valid (fresh cadet), 50 is maximum
    years_experience: int = Field(
        ge=0,
        le=50,
        description="Years of space experience, 0-50",
    )

    # is_active: mission validator checks all crew must be active
    is_active: bool = Field(
        default=True,
        description="Whether crew member is currently active duty",
    )


class SpaceMission(BaseModel):
    """
    Mission record containing a list of validated CrewMember models.

    Pydantic validates each CrewMember individually first.  Only when
    every crew member passes their own field constraints does the
    @model_validator run to check mission-level safety rules.

    Nested validation order:
      1. SpaceMission field types are checked (mission_id is str, etc.)
      2. Each CrewMember in the crew list is fully validated.
      3. SpaceMission's own Field constraints run (ge/le/min_length).
      4. @model_validator(mode='after') runs with access to all fields
         including the fully-validated crew list.
    """

    mission_id: str = Field(
        min_length=5,
        max_length=15,
        description="Mission identifier, 5-15 chars, must start with M",
    )

    mission_name: str = Field(
        min_length=3,
        max_length=100,
        description="Human-readable mission name, 3-100 characters",
    )

    destination: str = Field(
        min_length=3,
        max_length=50,
        description="Mission destination, 3-50 characters",
    )

    # launch_date: ISO 8601 strings are auto-coerced to datetime
    launch_date: datetime = Field(
        description="Planned launch datetime",
    )

    # duration_days: 1 day to 10 years (3650 days)
    # missions > 365 days trigger the experience requirement
    duration_days: int = Field(
        ge=1,
        le=3650,
        description="Mission duration in days, 1-3650 (max 10 years)",
    )

    # crew: list of CrewMember models, 1 to 12 members
    # Each entry is validated as a full CrewMember before this model's
    # validator runs
    crew: list[CrewMember] = Field(
        min_length=1,
        max_length=12,
        description="Mission crew, 1-12 validated CrewMember models",
    )

    mission_status: str = Field(
        default="planned",
        description="Current mission status",
    )

    # budget_millions: 1M minimum, 10000M (10 billion) maximum
    budget_millions: float = Field(
        ge=1.0,
        le=10000.0,
        description="Mission budget in millions of dollars",
    )

    @model_validator(mode='after')
    def validate_mission_rules(self) -> 'SpaceMission':
        """
        Mission-level safety rules applied after all crew are validated.

        At this point self.crew is a list of fully-validated CrewMember
        instances, so we can safely read their .rank, .years_experience,
        and .is_active attributes.

        Rules:
          1. mission_id must start with 'M'
          2. At least one commander or captain in crew
          3. Long missions (> 365 days) need 50% experienced crew (5+yr)
          4. All crew members must be active
        """

        # Rule 1: mission ID prefix
        if not self.mission_id.startswith("M"):
            raise ValueError(
                "Mission ID must start with 'M' "
                f"(got '{self.mission_id}')"
            )

        # Rule 2: command structure check
        # Any mission needs at least one person who can command it.
        senior_ranks: set[Rank] = {Rank.commander, Rank.captain}
        has_command: bool = any(
            m.rank in senior_ranks for m in self.crew
        )
        if not has_command:
            raise ValueError(
                "Mission must have at least one Commander or Captain"
            )

        # Rule 3: long-mission experience requirement
        # Missions longer than a year need a majority of experienced crew
        # to handle the increased complexity and risk.
        if self.duration_days > 365:
            experienced: int = sum(
                1 for m in self.crew if m.years_experience >= 5
            )
            total: int = len(self.crew)
            # Use integer arithmetic: need experienced * 2 >= total
            if experienced * 2 < total:
                pct: int = round(experienced / total * 100)
                raise ValueError(
                    f"Long missions (> 365 days) need at least 50% "
                    f"experienced crew (5+ years). "
                    f"Current: {experienced}/{total} ({pct}%)"
                )

        # Rule 4: no inactive crew on a mission
        inactive: list[str] = [
            m.name for m in self.crew if not m.is_active
        ]
        if inactive:
            names: str = ", ".join(inactive)
            raise ValueError(
                f"All crew must be active. Inactive members: {names}"
            )

        return self

# ---------------------------------------------------------------- display


def display_mission(mission: SpaceMission) -> None:
    """
    Pretty-print a validated SpaceMission and its full crew roster.

    Demonstrates accessing nested model attributes directly - Pydantic
    guarantees every CrewMember here has already passed validation.
    """
    print_yellowsub("Valid mission created")

    print_kv("Mission", mission.mission_name, "GREEN")
    print_kv("ID", mission.mission_id, "GREEN")
    print_kv("Destination", mission.destination, "CYAN")
    print_kv(
        "Launch",
        mission.launch_date.strftime("%Y-%m-%d"),
        "GREEN",
    )
    print_kv("Duration", f"{mission.duration_days} days", "CYAN")
    print_kv("Budget", f"${mission.budget_millions}M", "GREEN")
    print_kv("Status", mission.mission_status, "YELLOW")
    print_kv("Crew size", str(len(mission.crew)), "GREEN")

    print_animation("\n  Crew roster:", "YELLOW")
    for member in mission.crew:
        exp_str: str = f"{member.years_experience}yr exp"
        line: str = (
            f"    - {member.name} ({member.rank.value})"
            f"  |  {member.specialization}  |  {exp_str}"
        )
        print_animation(line, "CYAN")


def display_validation_error(error: ValidationError) -> None:
    """
    Print all validation errors, handling nested model error paths.

    Nested model errors have longer loc tuples, e.g.:
      ('crew', 2, 'age')  ->  crew member at index 2, field 'age'
      ()                  ->  mission-level model_validator rule
      ('mission_id',)     ->  top-level field on SpaceMission

    We format the loc tuple into a readable path so it is clear
    whether the error came from a crew member or from the mission.
    """
    count: int = error.error_count()
    print_yellowsub(f"Validation errors caught ({count} found)")

    for err in error.errors():
        loc = err["loc"]
        if not loc:
            field: str = "mission rule"
        elif len(loc) == 3 and loc[0] == "crew":
            # Nested crew member error: ('crew', index, 'field')
            field = f"crew[{loc[1]}].{loc[2]}"
        else:
            field = " -> ".join(str(p) for p in loc)
        message: str = err["msg"]
        print_animation(
            f"  [{field}]\t{message}".expandtabs(TAB_SPACE), "RED"
        )

# ---------------------------------------------------------------- main


def main() -> None:
    """
    Demonstrate SpaceMission validation across four scenarios.

    Scenario 1: valid long-duration Mars mission with experienced crew.
    Scenario 2: nested field error - one crew member has invalid age.
    Scenario 3: mission rule - no commander or captain in crew.
    Scenario 4: mission rule - long mission with inexperienced crew.
    """
    print_animation(
        "\n\t=== Exercise 2: Space Crew Management ===\n",
        "PURPLE",
        SLOW_TIME,
    )

    # ── Scenario 1: valid Mars mission ───────────────────────────────
    # 900-day mission, 3 crew, all experienced, has a commander.
    # All four validation rules pass.
    print_section_header("Scenario 1 - Valid long-duration Mars mission")

    mission = SpaceMission(
        mission_id="M2024_MARS",
        mission_name="Mars Colony Establishment",
        destination="Mars",
        launch_date="2024-06-01T09:00:00",
        duration_days=900,
        budget_millions=2500.0,
        crew=[
            CrewMember(
                member_id="CM001",
                name="Sarah Connor",
                rank="commander",
                age=42,
                specialization="Mission Command",
                years_experience=18,
            ),
            CrewMember(
                member_id="CM002",
                name="John Smith",
                rank="lieutenant",
                age=35,
                specialization="Navigation",
                years_experience=10,
            ),
            CrewMember(
                member_id="CM003",
                name="Alice Johnson",
                rank="officer",
                age=29,
                specialization="Engineering",
                years_experience=6,
            ),
        ],
    )

    display_mission(mission)

    # ── Scenario 2: nested field error ───────────────────────────────
    # One crew member has age=200, which violates CrewMember's le=80.
    # The error loc will be ('crew', 1, 'age') - note the index.
    # The mission-level validator never runs because crew validation
    # fails first.
    print_section_header("Scenario 2 - Invalid crew member field")

    print_animation(
        "  crew[1].age=200 violates CrewMember's le=80 constraint.",
        "CYAN",
    )
    print_animation(
        "  Error path will show: crew[1].age\n", "YELLOW"
    )

    try:
        SpaceMission(
            mission_id="M2024_ERR",
            mission_name="Error Demo Mission",
            destination="Moon",
            launch_date="2024-06-01T09:00:00",
            duration_days=30,
            budget_millions=100.0,
            crew=[
                CrewMember(
                    member_id="CM001",
                    name="Valid Crew",
                    rank="captain",
                    age=40,
                    specialization="Command",
                    years_experience=15,
                ),
                CrewMember(
                    member_id="CM002",
                    name="Ancient Astronaut",
                    rank="officer",
                    age=200,
                    specialization="Archaeology",
                    years_experience=50,
                ),
            ],
        )
    except ValidationError as exc:
        display_validation_error(exc)

    # ── Scenario 3: mission rule - no senior officer ──────────────────
    # All crew members are individually valid (cadet and officer are
    # perfectly fine ranks). Only the model_validator catches that
    # neither is a commander or captain.
    print_section_header("Scenario 3 - No commander or captain")

    print_animation(
        "  Both crew members are valid individually.", "CYAN"
    )
    print_animation(
        "  Only the mission model_validator catches the missing"
        " command.\n",
        "YELLOW",
    )

    try:
        SpaceMission(
            mission_id="M2024_NOC",
            mission_name="No Command Mission",
            destination="Venus",
            launch_date="2024-09-01T00:00:00",
            duration_days=180,
            budget_millions=500.0,
            crew=[
                CrewMember(
                    member_id="CM010",
                    name="Junior One",
                    rank="cadet",
                    age=22,
                    specialization="Science",
                    years_experience=0,
                ),
                CrewMember(
                    member_id="CM011",
                    name="Junior Two",
                    rank="officer",
                    age=27,
                    specialization="Medical",
                    years_experience=3,
                ),
            ],
        )
    except ValidationError as exc:
        display_validation_error(exc)

    # ── Scenario 4: long mission, inexperienced crew ──────────────────
    # 600-day mission (> 365) but only 1 of 3 crew has 5+ years exp.
    # That is 33% experienced - below the required 50%.
    # The command rule passes (there is a captain), but the experience
    # rule fires.
    print_section_header("Scenario 4 - Long mission, green crew")

    print_animation(
        "  600-day mission: needs 50% crew with 5+ years experience.",
        "CYAN",
    )
    print_animation(
        "  1/3 experienced = 33%  ->  mission rule rejects this.\n",
        "YELLOW",
    )

    try:
        SpaceMission(
            mission_id="M2024_GRN",
            mission_name="Green Crew Long Haul",
            destination="Jupiter",
            launch_date="2025-01-15T00:00:00",
            duration_days=600,
            budget_millions=1200.0,
            crew=[
                CrewMember(
                    member_id="CM020",
                    name="Veteran Star",
                    rank="captain",
                    age=45,
                    specialization="Command",
                    years_experience=20,
                ),
                CrewMember(
                    member_id="CM021",
                    name="Fresh Recruit",
                    rank="officer",
                    age=24,
                    specialization="Engineering",
                    years_experience=1,
                ),
                CrewMember(
                    member_id="CM022",
                    name="New Graduate",
                    rank="cadet",
                    age=22,
                    specialization="Science",
                    years_experience=0,
                ),
            ],
        )
    except ValidationError as exc:
        display_validation_error(exc)

    print_animation(
        "\n  Scenarios 3 and 4 show mission-level rules catching what",
        "CYAN",
    )
    print_animation(
        "  individual CrewMember validation cannot see on its own.",
        "CYAN",
    )
    print_animation(
        "  Scenario 2 shows the nested error path: crew[1].age\n",
        "GREEN",
    )

    print_animation(
        "\n=== space_crew.py finished ===\n",
        "PURPLE",
        SLOW_TIME,
    )


if __name__ == "__main__":
    main()
