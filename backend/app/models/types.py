from enum import StrEnum

from sqlalchemy import Enum


def enum_column(enum_class: type[StrEnum]) -> Enum:
    """Store the enum's value as VARCHAR plus a CHECK, so adding a value is a small migration."""
    return Enum(
        enum_class,
        native_enum=False,
        length=30,
        create_constraint=True,
        name=enum_class.__name__.lower(),
        values_callable=lambda members: [member.value for member in members],
    )
