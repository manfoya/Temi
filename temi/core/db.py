"""Database access. Every query runs inside a scope that says who is asking."""

from collections.abc import Iterator
from contextlib import contextmanager
from uuid import UUID

from sqlalchemy import MetaData, text
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker


class Base(DeclarativeBase):
    metadata = MetaData(
        naming_convention={
            "ix": "ix_%(column_0_label)s",
            "uq": "uq_%(table_name)s_%(column_0_N_name)s",
            "ck": "ck_%(table_name)s_%(constraint_name)s",
            "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
            "pk": "pk_%(table_name)s",
        }
    )


@contextmanager
def scope(
    factory: sessionmaker[Session],
    *,
    school_id: UUID | None = None,
    user_id: UUID | None = None,
    super_admin: bool = False,
) -> Iterator[Session]:
    """One transaction, limited by row-level security to what this caller may see.

    The settings last for the transaction only, so a pooled connection never
    carries one school's identity into the next request.
    """
    with factory.begin() as session:
        session.execute(
            text(
                "SELECT set_config('temi.school_id', :school, true),"
                " set_config('temi.user_id', :user, true),"
                " set_config('temi.super_admin', :super, true)"
            ),
            {
                "school": str(school_id or ""),
                "user": str(user_id or ""),
                "super": "on" if super_admin else "off",
            },
        )
        yield session
