from __future__ import annotations

import json
import os
from typing import Any, Optional

from fastapi import APIRouter, Depends, Header, HTTPException, status
from sqlalchemy import func
from sqlalchemy.orm import Session, selectinload

from app.core.database import get_db
from app.models.models import FormData, Task, Template, TemplateField, User
from app.schemas.schemas import ExternalTaskCompletionPage, ExternalTaskListPage


def require_external_api_key(
    x_api_key: str | None = Header(default=None, alias="X-API-Key"),
) -> None:
    expected = (os.getenv("EXTERNAL_API_KEY") or "").strip()
    if not expected:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="External API not configured",
        )
    if not x_api_key or x_api_key.strip() != expected:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid API key")


router = APIRouter(dependencies=[Depends(require_external_api_key)])


def _find_user_by_username(db: Session, username: str) -> Optional[User]:
    u = (username or "").strip()
    if not u:
        return None
    return db.query(User).filter(func.lower(User.username) == u.lower()).first()


def _safe_load_json(s: Any) -> dict:
    if not s:
        return {}
    if isinstance(s, dict):
        return s
    try:
        v = json.loads(str(s))
        return v if isinstance(v, dict) else {}
    except Exception:
        return {}


def _extract_field_values(template: Optional[Template], form_data: Optional[FormData]) -> tuple[dict[str, Any], Optional[str]]:
    payload = _safe_load_json(getattr(form_data, "form_data", None))
    preview_image = None
    if "__preview_image" in payload:
        preview_image = str(payload.get("__preview_image") or "").strip() or None

    out: dict[str, Any] = {}
    fields = list(getattr(template, "fields", []) or []) if template else []
    fields_sorted = sorted(fields, key=lambda tf: int(getattr(tf, "sort", 0) or 0))
    for tf in fields_sorted:
        fid = getattr(tf, "field_id", None)
        fobj = getattr(tf, "field", None)
        fname = str(getattr(fobj, "field_name", "") or "").strip()
        if not fname:
            continue
        val = None
        if fid is not None:
            for k in (str(int(fid)), int(fid) if isinstance(fid, (int, float)) else None, str(fid)):
                if k is None:
                    continue
                if k in payload:
                    val = payload.get(k)
                    break
        if val is None and fname in payload:
            val = payload.get(fname)
        out[fname] = val
    return out, preview_image


@router.get("/user/tasks", response_model=ExternalTaskListPage)
def external_list_user_tasks(
    username: str,
    skip: int = 0,
    limit: int = 50,
    db: Session = Depends(get_db),
):
    user = _find_user_by_username(db, username)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    base = (
        db.query(Task)
        .options(
            selectinload(Task.template).load_only(
                Template.template_id, Template.template_name, Template.model_type, Template.status, Template.tag
            )
        )
        .filter(Task.target_user_id == user.user_id)
    )
    total = int(base.count() or 0)
    items = base.order_by(Task.create_time.desc()).offset(skip).limit(limit).all()

    out_items = []
    for t in items:
        out_items.append(
            {
                "task_id": int(t.task_id),
                "task_name": str(t.task_name),
                "template_id": int(t.template_id),
                "template_name": str(t.template.template_name) if getattr(t, "template", None) else None,
                "deadline": t.deadline,
                "priority": int(t.priority),
                "status": int(t.status),
                "create_time": t.create_time,
                "update_time": t.update_time,
            }
        )
    return {"username": user.username, "items": out_items, "total": total}


@router.get("/task/completion", response_model=ExternalTaskCompletionPage)
def external_get_task_completion(
    username: str,
    task_name: str,
    db: Session = Depends(get_db),
):
    user = _find_user_by_username(db, username)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    tn = (task_name or "").strip()
    if not tn:
        raise HTTPException(status_code=400, detail="task_name is required")

    base = (
        db.query(Task)
        .options(
            selectinload(Task.template)
            .selectinload(Template.fields)
            .selectinload(TemplateField.field),
            selectinload(Task.form_data),
        )
        .filter(Task.target_user_id == user.user_id)
        .filter(Task.task_name == tn)
    )

    items = base.order_by(Task.create_time.desc()).all()
    if not items:
        return {"username": user.username, "task_name": tn, "items": [], "total": 0}

    out_items = []
    for t in items:
        field_values, preview_image = _extract_field_values(getattr(t, "template", None), getattr(t, "form_data", None))
        fd = getattr(t, "form_data", None)
        submitted = bool(fd and int(getattr(fd, "status", 0) or 0) == 1)
        out_items.append(
            {
                "task_id": int(t.task_id),
                "task_name": str(t.task_name),
                "template_id": int(t.template_id),
                "template_name": str(t.template.template_name) if getattr(t, "template", None) else None,
                "status": int(t.status),
                "deadline": t.deadline,
                "priority": int(t.priority),
                "create_time": t.create_time,
                "update_time": t.update_time,
                "submitted": submitted,
                "field_values": field_values,
                "preview_image": preview_image,
            }
        )

    return {"username": user.username, "task_name": tn, "items": out_items, "total": len(out_items)}

