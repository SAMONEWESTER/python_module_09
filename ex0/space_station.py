"""
space_station.py - Exercise 0: Space Station Data.

Demonstrates basic Pydantic model creation with BaseModel and Field
validation. Models incoming telemetry from space stations across the
Cosmic Data Observatory network.
"""

from datetime import datetime
from time import sleep
from typing import Optional

from pydantic import BaseModel, Field, ValidationError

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

# ---------------------------------------------------------------- model


class SpaceStation(BaseModel):
    """
    Pydantic model representing a space station telemetry report.

    Each field uses Field() to declare validation constraints.
    Pydantic enforces these automatically on instantiation - no manual
    if-statements needed.  Passing invalid data raises ValidationError.

    Type coercion note: if you pass a string like "2024-01-15T10:30:00"
    for last_maintenance, Pydantic automatically converts it to a real
    datetime object.  Passing "hello" would raise a ValidationError
    because it cannot be parsed as a valid datetime.
    """

    # station_id: 3-10 chars - short enough to be a code, long enough
    # to be meaningful (e.g. "ISS001", "ALPHA-7")
    station_id: str = Field(
        min_length=3,
        max_length=10,
        description="Unique station identifier, 3-10 characters",
    )

    # name: human-readable label, capped at 50 to fit display layouts
    name: str = Field(
        min_length=1,
        max_length=50,
        description="Full station name, 1-50 characters",
    )

    # crew_size: safety constraint - stations hold 1 to 20 people
    # ge = greater-than-or-equal, le = less-than-or-equal
    crew_size: int = Field(
        ge=1,
        le=20,
        description="Number of crew members currently aboard",
    )

    # power_level: percentage 0-100; below ~20% triggers emergency
    power_level: float = Field(
        ge=0.0,
        le=100.0,
        description="Current power level as a percentage",
    )

    # oxygen_level: percentage 0-100; critical if below ~19.5%
    oxygen_level: float = Field(
        ge=0.0,
        le=100.0,
        description="Current oxygen level as a percentage",
    )

    # last_maintenance: plain datetime - Pydantic auto-coerces ISO 8601
    # strings, so "2024-01-15T10:30:00" becomes datetime(2024, 1, 15, ...)
    last_maintenance: datetime = Field(
        description="Timestamp of the last maintenance check",
    )

    # is_operational: defaults True so new stations start as active
    is_operational: bool = Field(
        default=True,
        description="Whether the station is currently operational",
    )

    # notes: fully optional - None if not supplied, capped at 200 chars
    notes: Optional[str] = Field(
        default=None,
        max_length=200,
        description="Optional free-text notes, max 200 characters",
    )

# ---------------------------------------------------------------- display


def display_station(station: SpaceStation) -> None:
    """
    Pretty-print a validated SpaceStation instance.

    Reads directly from the model's attributes - Pydantic guarantees
    every value here has already passed validation.
    """
    print_yellowsub("Valid station created")

    status: str = "Operational" if station.is_operational else "Offline"
    status_color: str = "GREEN" if station.is_operational else "RED"

    print_kv("ID", station.station_id, "GREEN")
    print_kv("Name", station.name, "GREEN")
    print_kv("Crew", f"{station.crew_size} people", "GREEN")
    print_kv("Power", f"{station.power_level}%", "CYAN")
    print_kv("Oxygen", f"{station.oxygen_level}%", "CYAN")
    print_kv(
        "Last maintenance",
        station.last_maintenance.strftime("%Y-%m-%d %H:%M"),
        "GREEN",
    )
    print_kv("Status", status, status_color)

    if station.notes:
        print_kv("Notes", station.notes, "YELLOW")


def display_validation_error(error: ValidationError) -> None:
    """
    Print every validation error from a failed model instantiation.

    ValidationError.errors() returns a list of dicts, each containing:
      - 'loc'  : tuple of field names showing where the error occurred
      - 'msg'  : human-readable description of what went wrong
      - 'type' : machine-readable error type (e.g. 'less_than_equal')

    We print the field location and message so it is easy to see which
    field caused the failure and why.
    """
    count: int = error.error_count()
    print_yellowsub(f"Validation errors caught ({count} found)")

    for err in error.errors():
        # loc is a tuple like ('crew_size',) - join for readability
        field: str = " -> ".join(str(part) for part in err["loc"])
        message: str = err["msg"]
        print_animation(f"  [{field}]\t{message}".expandtabs(TAB_SPACE), "RED")

# ---------------------------------------------------------------- main


def main() -> None:
    """
    Demonstrate SpaceStation validation with a valid and invalid case.

    Shows:
      1. Successful instantiation with a string datetime (auto-coerced).
      2. Failed instantiation with crew_size > 20 and power_level > 100,
         with Pydantic's error messages extracted and displayed.
    """
    print_animation(
        "\n\t=== Exercise 0: Space Station Data ===\n",
        "PURPLE",
        SLOW_TIME,
    )

    # ── Scenario 1: valid station ─────────────────────────────────────
    # Note: last_maintenance is passed as a plain ISO 8601 string.
    # Pydantic silently converts it to datetime(2024, 3, 15, 8, 0, 0).
    # This is type coercion in action - no explicit parsing needed.
    print_section_header("Scenario 1 - Creating a valid station")

    station = SpaceStation(
        station_id="ISS001",
        name="International Space Station",
        crew_size=6,
        power_level=85.5,
        oxygen_level=92.3,
        last_maintenance="2024-03-15T08:00:00",
        is_operational=True,
        notes="All systems nominal. Resupply mission due in 14 days.",
    )

    display_station(station)

    # ── Scenario 2: string coercion demo ─────────────────────────────
    # Explicitly show that a string timestamp becomes a real datetime.
    print_section_header("Scenario 2 - Datetime string coercion")

    print_animation(
        "  Passing last_maintenance as a plain string...", "CYAN"
    )
    raw_string: str = "2024-06-21T14:30:00"
    coercion_station = SpaceStation(
        station_id="DEMO1",
        name="Coercion Demo Station",
        crew_size=3,
        power_level=70.0,
        oxygen_level=88.0,
        last_maintenance=raw_string,
    )
    print_kv("Input string", raw_string, "YELLOW")
    print_kv(
        "Stored as",
        repr(coercion_station.last_maintenance),
        "GREEN",
    )
    print_animation(
        "  Pydantic converted the string to a datetime automatically.",
        "GREEN",
    )

    # ── Scenario 3: invalid station - multiple field violations ───────
    # crew_size=50 violates le=20
    # power_level=150.0 violates le=100.0
    # station_id="X" violates min_length=3
    # Pydantic collects ALL errors and raises a single ValidationError.
    print_section_header("Scenario 3 - Invalid station (expected errors)")

    print_animation(
        "  Attempting to create station with:", "CYAN"
    )
    print_animation(
        "    station_id='X'\t(min length is 3)\n".expandtabs(TAB_SPACE + 24),
        "YELLOW"
    )
    print_animation(
        "    name=40\t"
        "(should be a string not an integer)\n".expandtabs(TAB_SPACE + 24),
        "YELLOW"
    )
    print_animation(
        "    crew_size=50\t(max is 20)".expandtabs(TAB_SPACE + 24), "YELLOW"
    )
    print_animation(
        "    power_level=150.0\t(max is 100.0)".expandtabs(TAB_SPACE + 24),
        "YELLOW"
    )
    print_animation(
        "    oxygen_level=101.0\t(max is 100.0)".expandtabs(TAB_SPACE + 24),
        "YELLOW"
    )
    print_animation(
        "    last_maintenance=2024-0a-01T00:a0:0b\t"
        "(not a valid date and time)".expandtabs(TAB_SPACE),
        "YELLOW"
    )

    try:
        SpaceStation(
            station_id="X",
            name=40,
            crew_size=50,
            power_level=150.0,
            oxygen_level=101.0,
            last_maintenance="2024-0a-01T00:a0:0b",
        )
    except ValidationError as exc:
        display_validation_error(exc)

        print_animation(
            f"\n  Pydantic caught all {exc.error_count()} errors"
            " in a single pass.\n",
            "GREEN",
        )

    print_animation(
        "\n=== space_station.py finished ===\n",
        "PURPLE",
        SLOW_TIME,
    )


if __name__ == "__main__":
    main()
