from fastapi import APIRouter
from sqlalchemy import select

from app.core.errors import Conflict, NotFound
from app.core.security import hash_password
from app.models import Role, User
from app.routers.deps import CurrentManager, Db, commit_unique
from app.schemas.user import UserCreate, UserOut, UserUpdate

router = APIRouter(prefix="/users", tags=["team"])


@router.get("", response_model=list[UserOut])
def list_users(db: Db, _: CurrentManager):
    return db.scalars(select(User).order_by(User.name)).all()


@router.post("", response_model=UserOut, status_code=201)
def create_user(data: UserCreate, db: Db, _: CurrentManager):
    user = User(
        name=data.name,
        email=data.email,
        role=data.role,
        password_hash=hash_password(data.password),
    )
    db.add(user)
    commit_unique(db, {"email": "Someone already uses this email."})
    return user


@router.put("/{user_id}", response_model=UserOut)
def update_user(user_id: int, data: UserUpdate, db: Db, manager: CurrentManager):
    user = db.get(User, user_id)
    if user is None:
        raise NotFound("User not found.")
    if user.id == manager.id and (not data.is_active or data.role != Role.MANAGER):
        raise Conflict("You cannot remove your own manager access.")
    user.name, user.role, user.is_active = data.name, data.role, data.is_active
    db.commit()
    return user
