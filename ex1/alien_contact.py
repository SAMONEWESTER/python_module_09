"""
alien_contact.py - Exercise 1: Alien Contact Logs.

Demonstrates cross-field validation using @model_validator(mode='after')
and Python Enums for constrained string fields.
Models incoming alien contact reports at the Cosmic Data Observatory.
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


class ContactType(str, Enum):
    """
    Allowed contact classification types.

    Inherits from both str and Enum so that values serialise as plain
    strings ("radio") rather than enum repr objects.  Pydantic v2
    expects this pattern for string enums.

    Passing any value not in this list raises a ValidationError
    before the model_validator even runs.
    """

    radio = "radio"
    visual = "visual"
    physical = "physical"
    telepathic = "telepathic"

# ---------------------------------------------------------------- model


class AlienContact(BaseModel):
    """
    Pydantic model representing an alien contact report.

    Field-level constraints (Field ge/le/min_length/max_length) are
    checked first.  If all fields pass, the @model_validator runs and
    applies cross-field business rules that require multiple values to
    be examined together.

    Business rules enforced by the validator:
      1. contact_id must start with 'AC'
      2. physical contact must be verified
      3. telepathic contact requires at least 3 witnesses
      4. signal strength > 7.0 must include a received message
    """

    # contact_id: 5-15 chars and must start with "AC" (checked in
    # model_validator since startswith is a cross-field-style string
    # rule that Field doesn't natively support with a pattern check
    # in this assignment's authorised toolset)
    contact_id: str = Field(
        min_length=5,
        max_length=15,
        description="Report identifier, 5-15 chars, must start with AC",
    )

    # timestamp: datetime of the contact event - ISO 8601 strings are
    # automatically coerced by Pydantic just like in Ex0
    timestamp: datetime = Field(
        description="UTC datetime when the contact occurred",
    )

    # location: where the contact was observed
    location: str = Field(
        min_length=3,
        max_length=100,
        description="Location description, 3-100 characters",
    )

    # contact_type: restricted to the four ContactType enum values.
    # Passing "audio" or "dream" raises a ValidationError immediately.
    contact_type: ContactType = Field(
        description="Classification of the contact event",
    )

    # signal_strength: 0.0-10.0 scale; above 7.0 triggers the
    # message_received requirement in the model_validator
    signal_strength: float = Field(
        ge=0.0,
        le=10.0,
        description="Signal strength on a 0.0-10.0 scale",
    )

    # duration_minutes: 1 minute minimum, 1440 = 24 hours maximum
    duration_minutes: int = Field(
        ge=1,
        le=1440,
        description="Contact duration in minutes, max 24 hours",
    )

    # witness_count: at least 1 required; telepathic contacts need 3+
    witness_count: int = Field(
        ge=1,
        le=100,
        description="Number of witnesses, 1-100",
    )

    # message_received: optional unless signal_strength > 7.0
    message_received: Optional[str] = Field(
        default=None,
        max_length=500,
        description="Decoded message content, max 500 characters",
    )

    # is_verified: defaults False; physical contacts must set this True
    is_verified: bool = Field(
        default=False,
        description="Whether the report has been officially verified",
    )

    @model_validator(mode='after')
    def validate_contact_rules(self) -> 'AlienContact':
        """
        Cross-field business rules that run after all fields are valid.

        At this point every attribute on self is already the correct
        Python type - contact_type is a ContactType enum value, floats
        are floats, etc.  We can safely compare them.

        Each rule raises ValueError with a clear message so the caller
        knows exactly which business constraint was violated.

        Must return self at the end - Pydantic uses the return value as
        the final model instance.  Forgetting return self causes the
        instantiation to silently return None.
        """

        # Rule 1: contact_id prefix
        # Checked here rather than with a regex Field pattern to keep
        # the error message human-friendly and consistent with the
        # other business rule messages below.
        if not self.contact_id.startswith("AC"):
            raise ValueError(
                "Contact ID must start with 'AC' "
                f"(got '{self.contact_id}')"
            )

        # Rule 2: physical contact must be independently verified
        # Unverified physical contact reports could be fabricated.
        if (
            self.contact_type == ContactType.physical
            and not self.is_verified
        ):
            raise ValueError(
                "Physical contact reports must be verified"
            )

        # Rule 3: telepathic contact needs multiple witnesses
        # A single person claiming telepathic contact is not credible.
        if (
            self.contact_type == ContactType.telepathic
            and self.witness_count < 3
        ):
            raise ValueError(
                "Telepathic contact requires at least 3 witnesses "
                f"(got {self.witness_count})"
            )

        # Rule 4: strong signals must have a decoded message logged
        # A signal above 7.0 is strong enough to decode - no message
        # means the report is incomplete.
        if (
            self.signal_strength > 7.0
            and self.message_received is None
        ):
            raise ValueError(
                "Strong signals (> 7.0) must include a received "
                f"message (signal was {self.signal_strength})"
            )

        # Always return self - Pydantic uses this as the model instance
        return self

# ---------------------------------------------------------------- display


def display_contact(contact: AlienContact) -> None:
    """
    Pretty-print a validated AlienContact report.

    contact_type.value extracts the plain string from the enum
    (e.g. "radio" instead of <ContactType.radio: 'radio'>).
    """
    print_yellowsub("Valid contact report")

    verified_str: str = "Yes" if contact.is_verified else "Pending"
    verified_color: str = "GREEN" if contact.is_verified else "YELLOW"

    print_kv("ID", contact.contact_id, "GREEN")
    print_kv(
        "Timestamp",
        contact.timestamp.strftime("%Y-%m-%d %H:%M"),
        "GREEN",
    )
    print_kv("Location", contact.location, "GREEN")
    print_kv("Type", contact.contact_type.value, "CYAN")
    print_kv("Signal", f"{contact.signal_strength}/10", "CYAN")
    print_kv("Duration", f"{contact.duration_minutes} minutes", "GREEN")
    print_kv("Witnesses", str(contact.witness_count), "GREEN")
    print_kv("Verified", verified_str, verified_color)

    if contact.message_received:
        print_kv("Message", f"'{contact.message_received}'", "PURPLE")


def display_validation_error(error: ValidationError) -> None:
    """
    Print validation errors from a failed AlienContact instantiation.

    Works for both field-level errors (from Field constraints) and
    model-level errors (from the @model_validator), because Pydantic
    wraps both in the same ValidationError with the same .errors() list.

    The only difference in the error dict is the 'loc' tuple:
      - Field error:  ('signal_strength',)
      - Model error:  ()   <- empty tuple, error is on the whole model
    """
    count: int = error.error_count()
    print_yellowsub(f"Validation errors caught ({count} found)")

    for err in error.errors():
        loc = err["loc"]
        # Model-level errors have an empty loc tuple - label them clearly
        if loc:
            field: str = " -> ".join(str(p) for p in loc)
        else:
            field = "model rule"
        message: str = err["msg"]
        print_animation(
            f"  [{field}]\t{message}".expandtabs(TAB_SPACE), "RED"
        )

# ---------------------------------------------------------------- main


def main() -> None:
    """
    Demonstrate AlienContact validation across four scenarios.

    Scenario 1: fully valid radio contact with strong signal + message.
    Scenario 2: invalid enum value - shows field-level enum rejection.
    Scenario 3: physical contact without verification - model_validator.
    Scenario 4: telepathic contact with too few witnesses - model_validator.
    """
    print_animation(
        "\n\t=== Exercise 1: Alien Contact Logs ===\n",
        "PURPLE",
        SLOW_TIME,
    )

    # ── Scenario 1: valid radio contact ──────────────────────────────
    # signal_strength=8.5 > 7.0, so message_received is required.
    # All four business rules pass here.
    print_section_header("Scenario 1 - Valid radio contact report")

    contact = AlienContact(
        contact_id="AC_2024_001",
        timestamp="2024-07-04T03:15:00",
        location="Area 51, Nevada, USA",
        contact_type="radio",
        signal_strength=8.5,
        duration_minutes=45,
        witness_count=5,
        message_received="Greetings from Zeta Reticuli",
        is_verified=True,
    )

    display_contact(contact)

    # ── Scenario 2: invalid enum value ───────────────────────────────
    # "dream" is not in ContactType - Pydantic rejects this at the
    # field level before the model_validator even runs.
    print_section_header("Scenario 2 - Invalid contact type (field error)")

    print_animation(
        "  Passing contact_type='dream' (not a valid ContactType)...",
        "CYAN",
    )
    print_animation(
        "  Valid values are: radio, visual, physical, telepathic\n",
        "YELLOW",
    )

    try:
        AlienContact(
            contact_id="AC_BAD_001",
            timestamp="2024-07-04T03:15:00",
            location="Roswell, New Mexico",
            contact_type="dream",
            signal_strength=3.0,
            duration_minutes=10,
            witness_count=1,
        )
    except ValidationError as exc:
        display_validation_error(exc)

    # ── Scenario 3: physical contact, not verified ───────────────────
    # All field constraints pass fine.  The model_validator fires and
    # catches that physical contact requires is_verified=True.
    print_section_header(
        "Scenario 3 - Physical contact without verification"
    )

    print_animation(
        "  contact_type='physical' but is_verified=False...", "CYAN"
    )
    print_animation(
        "  Fields are all valid - only the model rule catches this.\n",
        "YELLOW",
    )

    try:
        AlienContact(
            contact_id="AC_PHY_002",
            timestamp="2024-08-12T22:00:00",
            location="Tunguska, Siberia",
            contact_type="physical",
            signal_strength=6.0,
            duration_minutes=120,
            witness_count=4,
            is_verified=False,
        )
    except ValidationError as exc:
        display_validation_error(exc)

    # ── Scenario 4: telepathic contact, too few witnesses ─────────────
    # witness_count=1 passes the field constraint (ge=1) just fine.
    # Only the model_validator knows telepathic needs at least 3.
    print_section_header(
        "Scenario 4 - Telepathic contact with 1 witness"
    )

    print_animation(
        "  contact_type='telepathic' but witness_count=1...", "CYAN"
    )
    print_animation(
        "  Field constraint (ge=1) passes - model rule rejects it.\n",
        "YELLOW",
    )

    try:
        AlienContact(
            contact_id="AC_TEL_003",
            timestamp="2024-09-01T01:00:00",
            location="Skinwalker Ranch, Utah",
            contact_type="telepathic",
            signal_strength=4.5,
            duration_minutes=30,
            witness_count=1,
        )
    except ValidationError as exc:
        display_validation_error(exc)

    print_animation(
        "\n  Note: Scenarios 3 and 4 both passed all Field constraints.",
        "CYAN",
    )
    print_animation(
        "  Only @model_validator caught the cross-field rule violations.",
        "CYAN",
    )
    print_animation(
        "  This is the key difference between Field and model_validator.\n",
        "GREEN",
    )

    print_animation(
        "\n=== alien_contact.py finished ===\n",
        "PURPLE",
        SLOW_TIME,
    )


if __name__ == "__main__":
    main()
