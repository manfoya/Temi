from types import SimpleNamespace

import pytest
from sqlalchemy import func, select, update
from sqlalchemy.exc import ProgrammingError

from temi.core.db import scope
from temi.identity.models import Membership, Role, School, User


@pytest.fixture
def data(owner_db):
    """Two schools. Ada runs the first one, Bio the second, Carine works in both."""
    schools = [School(name="Les Palmiers", slug="palmiers"), School(name="Le Lac", slug="lac")]
    ada, bio, carine = (
        User(email=f"{name}@example.com", full_name=name.title(), password_hash="x")
        for name in ("ada", "bio", "carine")
    )
    with owner_db.begin() as session:
        session.add_all([*schools, ada, bio, carine])
        session.flush()
        for school, user, role in (
            (schools[0], ada, Role.ADMIN),
            (schools[1], bio, Role.ADMIN),
            (schools[0], carine, Role.TEACHER),
            (schools[1], carine, Role.ACCOUNTANT),
        ):
            session.add(Membership(school_id=school.id, user_id=user.id, role=role))
    return SimpleNamespace(palmiers=schools[0], lac=schools[1], ada=ada, bio=bio, carine=carine)


def count(session, model):
    return session.scalar(select(func.count()).select_from(model))


def test_a_school_sees_only_its_own_members(app_db, data):
    with scope(app_db, school_id=data.palmiers.id) as session:
        assert set(session.scalars(select(Membership.school_id))) == {data.palmiers.id}
        assert session.scalars(select(School.slug)).all() == ["palmiers"]


def test_without_a_scope_nothing_is_visible(app_db, data):
    with scope(app_db) as session:
        assert (count(session, School), count(session, Membership)) == (0, 0)


def test_the_scope_does_not_leak_to_the_next_request(app_db, data):
    with scope(app_db, school_id=data.palmiers.id):
        pass
    with app_db.begin() as session:
        assert count(session, Membership) == 0


def test_a_user_can_list_all_their_schools(app_db, data):
    with scope(app_db, user_id=data.carine.id) as session:
        assert set(session.scalars(select(School.slug))) == {"palmiers", "lac"}
        assert set(session.scalars(select(Membership.role))) == {Role.TEACHER, Role.ACCOUNTANT}


def test_cannot_add_a_member_to_another_school(app_db, data):
    with pytest.raises(ProgrammingError, match="row-level security"):
        with scope(app_db, school_id=data.palmiers.id) as session:
            session.add(
                Membership(school_id=data.lac.id, user_id=data.ada.id, role=Role.ACCOUNTANT)
            )


def test_cannot_change_a_member_of_another_school(app_db, data):
    with scope(app_db, school_id=data.palmiers.id) as session:
        result = session.execute(
            update(Membership).where(Membership.user_id == data.bio.id).values(is_active=False)
        )
        assert result.rowcount == 0


def test_only_the_super_admin_creates_schools(app_db, data):
    with scope(app_db, super_admin=True) as session:
        session.add(School(name="Nouvelle", slug="nouvelle"))
    with pytest.raises(ProgrammingError, match="row-level security"):
        with scope(app_db, school_id=data.palmiers.id) as session:
            session.add(School(name="Pirate", slug="pirate"))


def test_the_api_cannot_promote_a_super_admin(app_db, data):
    with pytest.raises(ProgrammingError, match="permission denied"):
        with scope(app_db, super_admin=True) as session:
            session.execute(update(User).values(is_super_admin=True))


def test_the_api_can_create_a_user(app_db, data):
    with scope(app_db, school_id=data.palmiers.id) as session:
        user = User(email="dossou@example.com", full_name="Dossou", password_hash="x")
        session.add(user)
        session.flush()
        session.refresh(user)
        assert (user.is_active, user.is_super_admin) == (True, False)
