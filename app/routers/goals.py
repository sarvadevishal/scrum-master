"""2026 Goals (Objectives + Key Results) CRUD."""
from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.deps import CurrentUser, get_current_user, get_db
from app.schemas import KRIn, KROut, ObjectiveIn, ObjectiveOut
from app.services import goal_service

router = APIRouter(prefix="/api", tags=["goals"])


@router.get("/goals", response_model=list[ObjectiveOut])
def list_goals(db: Session = Depends(get_db),
               user: CurrentUser = Depends(get_current_user)) -> list[ObjectiveOut]:
    return [ObjectiveOut.model_validate(o) for o in goal_service.list_goals(db, user.tenant_id)]


@router.post("/goals", response_model=ObjectiveOut)
def create(body: ObjectiveIn,
           db: Session = Depends(get_db),
           user: CurrentUser = Depends(get_current_user)) -> ObjectiveOut:
    o = goal_service.create_objective(db, user.tenant_id, body.model_dump())
    return ObjectiveOut.model_validate(o)


@router.put("/goals/{obj_id}", response_model=ObjectiveOut)
def update(obj_id: int, body: ObjectiveIn,
           db: Session = Depends(get_db),
           user: CurrentUser = Depends(get_current_user)) -> ObjectiveOut:
    o = goal_service.update_objective(db, user.tenant_id, obj_id, body.model_dump())
    return ObjectiveOut.model_validate(o)


@router.delete("/goals/{obj_id}")
def delete(obj_id: int,
           db: Session = Depends(get_db),
           user: CurrentUser = Depends(get_current_user)) -> dict:
    goal_service.delete_objective(db, user.tenant_id, obj_id)
    return {"ok": True}


@router.post("/goals/{obj_id}/krs", response_model=KROut)
def add_kr(obj_id: int, body: KRIn,
           db: Session = Depends(get_db),
           user: CurrentUser = Depends(get_current_user)) -> KROut:
    kr = goal_service.add_kr(db, user.tenant_id, obj_id, body.model_dump())
    return KROut.model_validate(kr)


@router.put("/krs/{kr_id}", response_model=KROut)
def update_kr(kr_id: int, body: KRIn,
              db: Session = Depends(get_db),
              user: CurrentUser = Depends(get_current_user)) -> KROut:
    kr = goal_service.update_kr(db, user.tenant_id, kr_id, body.model_dump())
    return KROut.model_validate(kr)


@router.delete("/krs/{kr_id}")
def delete_kr(kr_id: int,
              db: Session = Depends(get_db),
              user: CurrentUser = Depends(get_current_user)) -> dict:
    goal_service.delete_kr(db, user.tenant_id, kr_id)
    return {"ok": True}
