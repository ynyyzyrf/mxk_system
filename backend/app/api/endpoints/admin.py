import asyncio
import base64
import json
import pandas as pd
import io
from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File, Request, Query
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session, joinedload, selectinload, load_only
from typing import List, Optional
from datetime import datetime
from app.core.database import get_db
from app.models.models import User, Field, Template, TemplateField, Task, FieldGroup, FieldGroupItem, TemplateSection, FormData
from app.schemas.schemas import (
    UserOut, UserUpdate, 
    FieldOut, FieldCreate, FieldUpdate,
    TemplateOut, TemplateCreate, TemplateUpdate, TemplateListOut, TemplateOptionOut,
    TaskOut, TaskCreate,
    FieldGroupOut, FieldGroupCreate, FieldGroupUpdate,
    TemplateSectionBase, TemplateSectionOut,
    TaskPage, UserPage,
    AccountUserPage, AccountUserOut,
    TaskAssignBulkRequest, TaskAssignBulkResult,
    DashboardMemberPage, DashboardStats,
    DashboardLevelUserPage,
    DashboardTaskGroupPage,
    TaskGroupPage,
    TaskListPage
)
from app.api.deps import get_current_admin
from app.utils.drawio import extract_raw_xml
from app.core.integrations import (
    IntegrationError,
    fetch_rms_label_groups,
    normalize_account_user,
    pick_best_account_user,
    search_account_users,
)
from sqlalchemy.exc import IntegrityError, OperationalError, SQLAlchemyError
from sqlalchemy import func, case, and_, or_

router = APIRouter(dependencies=[Depends(get_current_admin)])


@router.get("/dashboard/member-completion", response_model=DashboardMemberPage)
def get_member_completion_dashboard(
    skip: int = 0,
    limit: int = 100,
    level: Optional[str] = None,
    keyword: Optional[str] = None,
    member_keyword: Optional[str] = Query(None, alias="memberKeyword"),
    member_keyword2: Optional[str] = Query(None, alias="member_keyword"),
    member_name: Optional[str] = Query(None, alias="member_name"),
    db: Session = Depends(get_db)
):
    effective_keyword = keyword or member_keyword or member_keyword2 or member_name
    user_query = db.query(User)
    if level:
        user_query = user_query.filter(User.level == level)
    if effective_keyword and str(effective_keyword).strip():
        kw = f"%{str(effective_keyword).strip()}%"
        user_query = user_query.filter(or_(User.nickname.ilike(kw), User.username.ilike(kw)))
    total = user_query.count()

    filters = []
    if level:
        filters.append(User.level == level)
    if effective_keyword and str(effective_keyword).strip():
        kw = f"%{str(effective_keyword).strip()}%"
        filters.append(or_(User.nickname.ilike(kw), User.username.ilike(kw)))

    rows = (
        db.query(
            User.user_id,
            User.nickname,
            User.username,
            User.level,
            func.count(Task.task_id).label("total_count"),
            func.sum(case((Task.status == 1, 1), else_=0)).label("completed_count"),
        )
        .outerjoin(Task, Task.target_user_id == User.user_id)
        .filter(*filters)
        .group_by(User.user_id)
        .order_by(User.user_id.asc())
        .offset(skip)
        .limit(limit)
        .all()
    )

    items = []
    for r in rows:
        total_count = int(r.total_count or 0)
        completed_count = int(r.completed_count or 0)
        completion_rate = (completed_count / total_count) if total_count > 0 else 0
        items.append({
            "user_id": int(r.user_id),
            "member_name": r.nickname or r.username,
            "level_tag": r.level,
            "completed_count": completed_count,
            "total_count": total_count,
            "completion_rate": round(completion_rate, 4),
        })

    return {"items": items, "total": total}


@router.get("/dashboard/member-tasks", response_model=TaskPage)
def get_dashboard_member_tasks(
    user_id: int,
    skip: int = 0,
    limit: int = 20,
    db: Session = Depends(get_db)
):
    query = (
        db.query(Task)
        .options(
            joinedload(Task.template),
            joinedload(Task.assign_user),
            joinedload(Task.target_user),
            joinedload(Task.form_data),
        )
        .filter(Task.target_user_id == user_id)
    )
    total = query.count()
    items = query.order_by(Task.create_time.desc()).offset(skip).limit(limit).all()
    return {"items": items, "total": total}


@router.get("/dashboard/task-groups", response_model=DashboardTaskGroupPage)
def get_dashboard_task_groups(
    template_id: int,
    skip: int = 0,
    limit: int = 200,
    db: Session = Depends(get_db)
):
    allowed_levels = ["4P", "4M", "5M", "6M"]

    def encode_task_key(payload: dict) -> str:
        raw = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
        return base64.urlsafe_b64encode(raw).decode("utf-8").rstrip("=")

    base_query = (
        db.query(
            Task.task_name.label("task_name"),
            Task.deadline.label("deadline"),
            Task.assign_user_id.label("assign_user_id"),
            func.min(Task.create_time).label("publish_time"),
            func.count(Task.task_id).label("total_count"),
            func.sum(case((Task.status == 1, 1), else_=0)).label("completed_count"),
        )
        .join(User, Task.target_user_id == User.user_id)
        .filter(Task.template_id == template_id)
        .filter(User.level.in_(allowed_levels))
        .group_by(Task.task_name, Task.deadline, Task.assign_user_id)
    )

    total = base_query.count()
    rows = (
        base_query.order_by(func.min(Task.create_time).desc())
        .offset(skip)
        .limit(limit)
        .all()
    )

    items = []
    for r in rows:
        deadline = r.deadline
        if isinstance(deadline, str):
            try:
                deadline = datetime.fromisoformat(deadline.replace("Z", "+00:00"))
            except Exception:
                deadline = datetime.fromisoformat(deadline.replace("Z", ""))

        publish_time = r.publish_time
        if isinstance(publish_time, str):
            try:
                publish_time = datetime.fromisoformat(publish_time.replace("Z", "+00:00"))
            except Exception:
                publish_time = datetime.fromisoformat(publish_time.replace("Z", ""))

        task_key = encode_task_key(
            {
                "template_id": int(template_id),
                "task_name": str(r.task_name),
                "deadline": deadline.isoformat() if isinstance(deadline, datetime) else str(r.deadline),
                "assign_user_id": int(r.assign_user_id),
            }
        )
        items.append(
            {
                "task_key": task_key,
                "task_name": r.task_name,
                "deadline": deadline,
                "assign_user_id": int(r.assign_user_id),
                "publish_time": publish_time,
                "total_count": int(r.total_count or 0),
                "completed_count": int(r.completed_count or 0),
            }
        )

    return {"items": items, "total": int(total or 0)}


@router.get("/dashboard/stats", response_model=DashboardStats)
def get_dashboard_stats(
    template_id: Optional[int] = None,
    level: Optional[str] = None,
    task_keys: Optional[str] = None,
    status: Optional[int] = None,
    db: Session = Depends(get_db)
):
    allowed_levels = ["4P", "4M", "5M", "6M"]
    selected_levels = [v for v in (level.split(",") if level else allowed_levels) if v in allowed_levels]
    if not selected_levels:
        selected_levels = allowed_levels

    def decode_task_key(key: str) -> dict:
        pad = "=" * (-len(key) % 4)
        raw = base64.urlsafe_b64decode((key + pad).encode("utf-8"))
        return json.loads(raw.decode("utf-8"))

    task_filters = [User.level.in_(selected_levels)]

    if template_id:
        task_filters.append(Task.template_id == template_id)

    key_conds = None
    if task_keys:
        keys = [k for k in task_keys.split(",") if k]
        conds = []
        for k in keys:
            try:
                payload = decode_task_key(k)
            except Exception:
                continue
            try:
                d = datetime.fromisoformat(str(payload.get("deadline", "")).replace("Z", "+00:00"))
                d = d.replace(tzinfo=None)
            except Exception:
                continue
            tid = payload.get("template_id")
            if template_id and tid and int(tid) != int(template_id):
                continue
            conds.append(
                and_(
                    Task.template_id == int(tid) if tid else Task.template_id == template_id,
                    Task.assign_user_id == int(payload.get("assign_user_id")),
                    Task.task_name == str(payload.get("task_name")),
                    Task.deadline == d,
                )
            )
        if conds:
            key_conds = or_(*conds)
        else:
            return {
                "total_members": 0,
                "overall_completion_rate": 0.0,
                "best_performance_label": "",
                "best_performance_rate": 0.0,
                "needs_improvement_label": "",
                "needs_improvement_rate": 0.0,
                "level_distribution": {},
            }

    if key_conds is not None:
        task_filters.append(key_conds)

    if status is not None:
        task_filters.append(Task.status == status)

    base_from = (
        db.query(Task)
        .join(User, Task.target_user_id == User.user_id)
        .join(Template, Task.template_id == Template.template_id)
        .filter(*task_filters)
    )

    total_tasks = int(base_from.with_entities(func.count(Task.task_id)).scalar() or 0)
    completed_tasks = int(
        base_from.with_entities(func.sum(case((Task.status == 1, 1), else_=0))).scalar() or 0
    )
    overall_completion_rate = (completed_tasks / total_tasks) if total_tasks > 0 else 0.0

    user_rows = (
        db.query(
            User.level.label("level"),
            func.count(func.distinct(User.user_id)).label("user_count"),
        )
        .select_from(Task)
        .join(User, Task.target_user_id == User.user_id)
        .join(Template, Task.template_id == Template.template_id)
        .filter(*task_filters)
        .group_by(User.level)
        .all()
    )
    level_distribution = {str(r.level): int(r.user_count or 0) for r in user_rows if r.level}
    total_members = sum(int(r.user_count or 0) for r in user_rows)

    perf_rows = (
        db.query(
            User.level.label("level"),
            func.count(Task.task_id).label("task_count"),
            func.sum(case((Task.status == 1, 1), else_=0)).label("done_count"),
        )
        .select_from(Task)
        .join(User, Task.target_user_id == User.user_id)
        .join(Template, Task.template_id == Template.template_id)
        .filter(*task_filters)
        .group_by(User.level)
        .all()
    )
    completion_by_level = {}
    for r in perf_rows:
        lvl = str(r.level)
        total_c = int(r.task_count or 0)
        done_c = int(r.done_count or 0)
        if total_c > 0:
            completion_by_level[lvl] = done_c / total_c

    best_performance_label = ""
    best_performance_rate = 0.0
    needs_improvement_label = ""
    needs_improvement_rate = 0.0
    if completion_by_level:
        best_level = max(completion_by_level, key=completion_by_level.get)
        worst_level = min(completion_by_level, key=completion_by_level.get)
        best_performance_label = f"{best_level} 模板完成率"
        best_performance_rate = round(completion_by_level[best_level], 4)
        needs_improvement_label = f"{worst_level} 模板完成率"
        needs_improvement_rate = round(completion_by_level[worst_level], 4)

    return {
        "total_members": int(total_members),
        "overall_completion_rate": round(overall_completion_rate, 4),
        "best_performance_label": best_performance_label,
        "best_performance_rate": best_performance_rate,
        "needs_improvement_label": needs_improvement_label,
        "needs_improvement_rate": needs_improvement_rate,
        "level_distribution": level_distribution,
    }


@router.get("/dashboard/level-users", response_model=DashboardLevelUserPage)
def get_dashboard_level_users(
    level: str,
    skip: int = 0,
    limit: int = 100,
    template_id: Optional[int] = None,
    task_keys: Optional[str] = None,
    status: Optional[int] = None,
    db: Session = Depends(get_db)
):
    allowed_levels = ["4P", "4M", "5M", "6M"]
    if level not in allowed_levels:
        raise HTTPException(status_code=400, detail="Invalid level")

    def decode_task_key(key: str) -> dict:
        pad = "=" * (-len(key) % 4)
        raw = base64.urlsafe_b64decode((key + pad).encode("utf-8"))
        return json.loads(raw.decode("utf-8"))

    base_filters = [User.level == level]
    if template_id:
        base_filters.append(Task.template_id == template_id)
    if status is not None:
        base_filters.append(Task.status == status)

    key_conds = None
    if task_keys:
        keys = [k for k in task_keys.split(",") if k]
        conds = []
        for k in keys:
            try:
                payload = decode_task_key(k)
            except Exception:
                continue
            try:
                d = datetime.fromisoformat(str(payload.get("deadline", "")).replace("Z", "+00:00"))
                d = d.replace(tzinfo=None)
            except Exception:
                continue
            tid = payload.get("template_id")
            if template_id and tid and int(tid) != int(template_id):
                continue
            conds.append(
                and_(
                    Task.template_id == int(tid) if tid else Task.template_id == template_id,
                    Task.assign_user_id == int(payload.get("assign_user_id")),
                    Task.task_name == str(payload.get("task_name")),
                    Task.deadline == d,
                )
            )
        if conds:
            key_conds = or_(*conds)
        else:
            return {"items": [], "total": 0}

    total_query = (
        db.query(func.count(func.distinct(User.user_id)))
        .select_from(Task)
        .join(User, Task.target_user_id == User.user_id)
        .join(Template, Task.template_id == Template.template_id)
        .filter(*base_filters)
    )
    if key_conds is not None:
        total_query = total_query.filter(key_conds)
    total = int(total_query.scalar() or 0)

    rows_query = (
        db.query(
            User.user_id,
            User.nickname,
            User.username,
            User.level,
            func.count(Task.task_id).label("total_count"),
            func.sum(case((Task.status == 1, 1), else_=0)).label("completed_count"),
        )
        .select_from(Task)
        .join(User, Task.target_user_id == User.user_id)
        .join(Template, Task.template_id == Template.template_id)
        .filter(*base_filters)
    )
    if key_conds is not None:
        rows_query = rows_query.filter(key_conds)

    rows = (
        rows_query.group_by(User.user_id)
        .order_by(User.user_id.asc())
        .offset(skip)
        .limit(limit)
        .all()
    )

    items = []
    for r in rows:
        total_count = int(r.total_count or 0)
        completed_count = int(r.completed_count or 0)
        completion_rate = (completed_count / total_count) if total_count > 0 else 0
        items.append(
            {
                "user_id": int(r.user_id),
                "member_name": r.nickname or r.username,
                "level_tag": str(r.level),
                "completed_count": completed_count,
                "total_count": total_count,
                "completion_rate": round(completion_rate, 4),
            }
        )

    return {"items": items, "total": total}


# --- 用戶管理 ---
@router.get("/user/list", response_model=UserPage)
def get_users(
    skip: int = 0,
    limit: int = 10,
    keyword: Optional[str] = None,
    db: Session = Depends(get_db)
):
    query = db.query(User)
    if keyword and keyword.strip():
        kw = f"%{keyword.strip().lower()}%"
        query = query.filter(
            or_(
                func.lower(User.username).like(kw),
                func.lower(User.nickname).like(kw),
            )
        )
    total = query.count()
    items = query.order_by(User.create_time.desc(), User.user_id.desc()).offset(skip).limit(limit).all()
    return {"items": items, "total": total}

@router.put("/user/edit/{user_id}", response_model=UserOut)
def update_user(user_id: int, user_in: UserUpdate, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.user_id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    update_data = user_in.dict(exclude_unset=True)
    for field, value in update_data.items():
        setattr(user, field, value)
    db.commit()
    db.refresh(user)
    return user

# --- 字段管理 ---
@router.get("/field/list", response_model=List[FieldOut])
def get_fields(template_id: Optional[int] = None, db: Session = Depends(get_db)):
    query = db.query(Field)
    
    # 如果傳入了 template_id，則進行篩選
    if template_id:
        query = query.join(TemplateField, Field.field_id == TemplateField.field_id)\
                     .filter(TemplateField.template_id == template_id)
    
    fields = query.all()

    if not fields:
        return fields

    field_ids = [int(f.field_id) for f in fields]
    rows = (
        db.query(TemplateField.field_id, Template.template_name)
        .join(Template, Template.template_id == TemplateField.template_id)
        .filter(TemplateField.field_id.in_(field_ids))
        .all()
    )
    name_map = {}
    for field_id, template_name in rows:
        fid = int(field_id)
        if fid not in name_map:
            name_map[fid] = []
        name_map[fid].append(str(template_name))

    for f in fields:
        fid = int(f.field_id)
        names = name_map.get(fid) or []
        if names:
            f.related_templates = sorted(set(names))
        else:
            f.related_templates = []
    return fields

@router.post("/field/add", response_model=FieldOut)
def create_field(field_in: FieldCreate, db: Session = Depends(get_db)):
    try:
        # 1. 轉換 Pydantic 模型為字典
        field_data = field_in.dict()
        
        # 2. 處理 field_options，確保它不是 None
        # 如果前端傳遞了空字符串或者未定義，我們將其設置為默認的空 JSON 數組
        if field_data.get('field_options') is None:
            field_data['field_options'] = ''
            
        # 3. 創建 Field 對象
        field = Field(**field_data)
        
        db.add(field)
        db.commit()
        db.refresh(field)
        return field
    except Exception as e:
        db.rollback()
        import traceback
        print(f"Error creating field: {e}")
        traceback.print_exc() # 打印詳細堆棧信息到後端控制台
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/field/import")
def import_fields(file: UploadFile = File(...), db: Session = Depends(get_db)):
    import openpyxl
    from io import BytesIO
    
    try:
        contents = file.file.read()
        wb = openpyxl.load_workbook(BytesIO(contents))
        sheet = wb.active
        
        imported_count = 0
        skipped_count = 0
        
        rows = list(sheet.rows)
        if not rows:
             return {"message": "Empty file", "imported": 0, "skipped": 0}
             
        start_index = 0
        first_cell = rows[0][0].value
        # 簡單判斷第一行是否為標題
        if first_cell and str(first_cell).strip() in ["Field Name", "字段名稱", "名稱", "Name", "字段名"]:
            start_index = 1
            
        for row in rows[start_index:]:
            field_name_cell = row[0].value
            if not field_name_cell:
                continue
                
            field_name = str(field_name_cell).strip()
            if not field_name:
                continue
                
            # 檢查是否已存在
            exists = db.query(Field).filter(Field.field_name == field_name).first()
            if exists:
                skipped_count += 1
                continue
                
            new_field = Field(
                field_name=field_name,
                field_type='text', # 默認單行文本
                field_desc='',
                field_options='',
                is_default=0
            )
            db.add(new_field)
            imported_count += 1
            
        db.commit()
        return {"message": f"成功導入 {imported_count} 個字段，跳過 {skipped_count} 個重複字段", "imported": imported_count, "skipped": skipped_count}
        
    except Exception as e:
        db.rollback()
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=400, detail=f"導入失敗: {str(e)}")

@router.put("/field/edit/{field_id}", response_model=FieldOut)
def update_field(field_id: int, field_in: FieldUpdate, db: Session = Depends(get_db)):
    field = db.query(Field).filter(Field.field_id == field_id).first()
    if not field:
        raise HTTPException(status_code=404, detail="Field not found")
    update_data = field_in.dict(exclude_unset=True)
    for f, value in update_data.items():
        setattr(field, f, value)
    db.commit()
    db.refresh(field)
    return field

@router.delete("/field/delete/{field_id}")
def delete_field(field_id: int, db: Session = Depends(get_db)):
    field = db.query(Field).filter(Field.field_id == field_id).first()
    if not field:
        raise HTTPException(status_code=404, detail="Field not found")
    # 檢查是否被模板引用
    count = db.query(TemplateField).filter(TemplateField.field_id == field_id).count()
    if count > 0:
        raise HTTPException(status_code=400, detail="Field is being used by templates")
    db.delete(field)
    db.commit()
    return {"message": "Field deleted"}

# --- 字段組管理 ---
@router.get("/field-group/list", response_model=List[FieldGroupOut])
def get_field_groups(db: Session = Depends(get_db)):
    try:
        # 使用 joinedload 預加載關聯字段，避免 N+1 查詢
        groups = db.query(FieldGroup).options(joinedload(FieldGroup.items).joinedload(FieldGroupItem.field)).all()
        
        # 轉換數據結構以匹配 Pydantic 模型
        result = []
        for group in groups:
            # 處理字段對象，確保 FieldOut 所需的屬性存在
            field_list = []
            for item in sorted(group.items, key=lambda x: x.sort):
                if item.field:
                    # 手動添加 related_templates 屬性，防止 Pydantic 序列化時報錯
                    # 因為 FieldOut 定義了這個字段，但數據庫模型中沒有，且這裡沒有像 get_fields 那樣進行查詢賦值
                    if not hasattr(item.field, 'related_templates'):
                        setattr(item.field, 'related_templates', [])
                    field_list.append(item.field)

            group_dict = {
                "group_id": group.group_id,
                "group_name": group.group_name,
                "group_desc": group.group_desc,
                "create_time": group.create_time,
                "update_time": group.update_time,
                "items": field_list
            }
            result.append(group_dict)
        return result
    except Exception as e:
        import traceback
        print(f"Error getting field groups: {e}")
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/field-group/add", response_model=FieldGroupOut)
def create_field_group(group_in: FieldGroupCreate, db: Session = Depends(get_db)):
    try:
        # 1. 創建組
        group = FieldGroup(
            group_name=group_in.group_name,
            group_desc=group_in.group_desc
        )
        db.add(group)
        db.flush()
        
        # 2. 添加關聯字段
        for index, field_id in enumerate(group_in.field_ids):
            item = FieldGroupItem(
                group_id=group.group_id,
                field_id=field_id,
                sort=index
            )
            db.add(item)
            
        db.commit()
        db.refresh(group)
        
        # 重新查詢以加載關聯數據
        group = db.query(FieldGroup).options(joinedload(FieldGroup.items).joinedload(FieldGroupItem.field)).filter(FieldGroup.group_id == group.group_id).first()
        
        # 處理字段對象
        field_list = []
        for item in sorted(group.items, key=lambda x: x.sort):
            if item.field:
                if not hasattr(item.field, 'related_templates'):
                    setattr(item.field, 'related_templates', [])
                field_list.append(item.field)

        return {
            "group_id": group.group_id,
            "group_name": group.group_name,
            "group_desc": group.group_desc,
            "create_time": group.create_time,
            "update_time": group.update_time,
            "items": field_list
        }
    except Exception as e:
        db.rollback()
        import traceback
        traceback.print_exc()
        # 即使報錯，也要確保返回的是字符串，而不是對象
        raise HTTPException(status_code=500, detail=str(e))

@router.put("/field-group/edit/{group_id}", response_model=FieldGroupOut)
def update_field_group(group_id: int, group_in: FieldGroupUpdate, db: Session = Depends(get_db)):
    group = db.query(FieldGroup).filter(FieldGroup.group_id == group_id).first()
    if not group:
        raise HTTPException(status_code=404, detail="Field group not found")
        
    try:
        # 更新基本信息
        if group_in.group_name is not None:
            group.group_name = group_in.group_name
        if group_in.group_desc is not None:
            group.group_desc = group_in.group_desc
            
        # 更新關聯字段
        if group_in.field_ids is not None:
            # 刪除舊關聯
            db.query(FieldGroupItem).filter(FieldGroupItem.group_id == group_id).delete()
            # 添加新關聯
            for index, field_id in enumerate(group_in.field_ids):
                item = FieldGroupItem(
                    group_id=group_id,
                    field_id=field_id,
                    sort=index
                )
                db.add(item)
                
        db.commit()
        
        # 重新查詢以加載關聯數據
        group = db.query(FieldGroup).options(joinedload(FieldGroup.items).joinedload(FieldGroupItem.field)).filter(FieldGroup.group_id == group_id).first()
        
        # 處理字段對象
        field_list = []
        for item in sorted(group.items, key=lambda x: x.sort):
            if item.field:
                if not hasattr(item.field, 'related_templates'):
                    setattr(item.field, 'related_templates', [])
                field_list.append(item.field)

        return {
            "group_id": group.group_id,
            "group_name": group.group_name,
            "group_desc": group.group_desc,
            "create_time": group.create_time,
            "update_time": group.update_time,
            "items": field_list
        }
    except Exception as e:
        db.rollback()
        import traceback
        traceback.print_exc()
        # 即使報錯，也要確保返回的是字符串，而不是對象
        raise HTTPException(status_code=500, detail=str(e))

@router.delete("/field-group/delete/{group_id}")
def delete_field_group(group_id: int, db: Session = Depends(get_db)):
    group = db.query(FieldGroup).filter(FieldGroup.group_id == group_id).first()
    if not group:
        raise HTTPException(status_code=404, detail="Field group not found")
        
    db.delete(group)
    db.commit()
    return {"message": "Field group deleted"}

def process_template_raw_xml(template: Template):
    """輔助函數：如果模板是畫布類型，提取其原始 XML"""
    if template and template.model_type == 2:
        template.raw_xml = extract_raw_xml(template.model_config_json)
    return template

# --- 模板管理 ---
@router.get("/template/list", response_model=List[TemplateListOut])
def get_templates(db: Session = Depends(get_db)):
    templates = (
        db.query(Template)
        .options(
            selectinload(Template.fields).selectinload(TemplateField.field),
            selectinload(Template.sections),
        )
        .all()
    )
    return templates

@router.get("/template/options", response_model=List[TemplateOptionOut])
def get_template_options(db: Session = Depends(get_db)):
    """獲取所有模板的簡要信息（用於前端下拉框篩選）"""
    templates = (
        db.query(Template)
        .options(load_only(Template.template_id, Template.template_name, Template.model_type, Template.status, Template.tag))
        .filter(Template.status != -1)
        .all()
    )
    return templates

@router.get("/template/{template_id}", response_model=TemplateOut)
def get_template(template_id: int, db: Session = Depends(get_db)):
    # 預加載 fields 和 sections，避免 N+1
    template = db.query(Template)\
        .options(
            joinedload(Template.fields).joinedload(TemplateField.field),
            joinedload(Template.sections)
        )\
        .filter(Template.template_id == template_id).first()
        
    if not template:
        raise HTTPException(status_code=404, detail="Template not found")
        
    # 處理 fields 裡的 field 對象，確保序列化正常
    for tf in template.fields:
        if tf.field and not hasattr(tf.field, 'related_templates'):
            setattr(tf.field, 'related_templates', [])
            
    return process_template_raw_xml(template)

@router.post("/template/add", response_model=TemplateOut)
def create_template(template_in: TemplateCreate, db: Session = Depends(get_db), current_user: User = Depends(get_current_admin)):
    try:
        template = Template(
            template_name=template_in.template_name,
            template_desc=template_in.template_desc,
            template_icon=template_in.template_icon,
            tag=template_in.tag,
            model_type=template_in.model_type,
            model_config_json=template_in.model_config_json,
            status=template_in.status,
            create_user=current_user.user_id
        )
        db.add(template)
        db.flush() # 獲取 template_id
        
        # 1. 保存分組 (Sections)
        section_map = {} # name -> section_id
        sections_in = list(template_in.sections or [])
        if not sections_in:
            derived_names = []
            for f in template_in.fields:
                if f.section_name and f.section_name not in derived_names:
                    derived_names.append(f.section_name)
            sections_in = [{"section_name": name, "sort": idx} for idx, name in enumerate(derived_names)]

        if sections_in:
            for s in sections_in:
                s_name = s.get("section_name") if isinstance(s, dict) else s.section_name
                s_sort = s.get("sort", 0) if isinstance(s, dict) else s.sort
                if s_name in section_map:
                    raise HTTPException(status_code=400, detail=f"Duplicate section_name: {s_name}")
                section = TemplateSection(
                    template_id=template.template_id,
                    section_name=s_name,
                    sort=s_sort
                )
                db.add(section)
                db.flush() # 獲取 section_id
                section_map[s_name] = section.section_id
        
        # 2. 保存字段關聯 (Fields)
        for f in template_in.fields:
            section_id = f.section_id
            if section_id is None and f.section_name:
                section_id = section_map.get(f.section_name)

            tf = TemplateField(
                template_id=template.template_id,
                field_id=f.field_id,
                section_id=section_id,
                sort=f.sort,
                is_required=f.is_required
            )
            db.add(tf)
        
        db.commit()
        db.refresh(template)
        
        # 重新加載以獲取完整數據
        template = db.query(Template)\
            .options(joinedload(Template.fields).joinedload(TemplateField.field), joinedload(Template.sections))\
            .filter(Template.template_id == template.template_id).first()
            
        for tf in template.fields:
            if tf.field: setattr(tf.field, 'related_templates', [])
            
        return template
    except Exception as e:
        db.rollback()
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))

@router.put("/template/edit/{template_id}", response_model=TemplateOut)
def update_template(template_id: int, template_in: TemplateUpdate, db: Session = Depends(get_db)):
    try:
        template = db.query(Template).filter(Template.template_id == template_id).first()
        if not template:
            raise HTTPException(status_code=404, detail="Template not found")
        
        # 更新基本信息
        update_data = template_in.dict(exclude_unset=True)
        fields_data = update_data.pop("fields", None)
        sections_data = update_data.pop("sections", None)
        
        exclude_fields = {"template_id", "create_time", "update_time", "use_count", "create_user"}
        for key, value in update_data.items():
            if key not in exclude_fields and hasattr(template, key):
                setattr(template, key, value)
        
        # 1. 更新分組 (Sections)
        name_to_id = None
        if template.model_type == 2:
            if (sections_data is None or (isinstance(sections_data, list) and len(sections_data) == 0)) and fields_data is not None:
                derived_names = []
                for f in fields_data:
                    f_section_name = f.get("section_name") if isinstance(f, dict) else getattr(f, "section_name", None)
                    if f_section_name and f_section_name not in derived_names:
                        derived_names.append(f_section_name)
                sections_data = [{"section_name": name, "sort": idx} for idx, name in enumerate(derived_names)]

        if sections_data is not None and template.model_type == 2:
            db.query(TemplateSection).filter(TemplateSection.template_id == template_id).delete()
            db.flush()

            name_to_id = {}
            for s in sections_data:
                s_name = s.get("section_name") if isinstance(s, dict) else s.section_name
                s_sort = s.get("sort", 0) if isinstance(s, dict) else s.sort

                if s_name in name_to_id:
                    raise HTTPException(status_code=400, detail=f"Duplicate section_name: {s_name}")

                new_section = TemplateSection(template_id=template_id, section_name=s_name, sort=s_sort)
                db.add(new_section)
                db.flush()
                name_to_id[s_name] = new_section.section_id

        # 2. 更新字段關聯 (Fields)
        if fields_data is not None and template.model_type == 2:
            db.query(TemplateField).filter(TemplateField.template_id == template_id).delete()
            for f in fields_data:
                field_id = f.get("field_id") if isinstance(f, dict) else getattr(f, "field_id", None)
                if field_id:
                    section_id = None
                    f_section_name = f.get("section_name") if isinstance(f, dict) else getattr(f, "section_name", None)
                    if f_section_name and name_to_id is not None:
                        section_id = name_to_id.get(f_section_name)
                    if section_id is None:
                        section_id = f.get("section_id") if isinstance(f, dict) else getattr(f, "section_id", None)

                    tf = TemplateField(
                        template_id=template_id,
                        field_id=field_id,
                        section_id=section_id,
                        sort=f.get("sort", 0) if isinstance(f, dict) else getattr(f, "sort", 0),
                        is_required=f.get("is_required", 0) if isinstance(f, dict) else getattr(f, "is_required", 0)
                    )
                    db.add(tf)
                
        db.commit()
        db.refresh(template)
        
        # 重新查詢
        template = db.query(Template)\
            .options(joinedload(Template.fields).joinedload(TemplateField.field), joinedload(Template.sections))\
            .filter(Template.template_id == template_id).first()
            
        for tf in template.fields:
            if tf.field: setattr(tf.field, 'related_templates', [])
            
        return template
    except Exception as e:
        db.rollback()
        import traceback
        error_msg = f"Error updating template {template_id}: {str(e)}\n{traceback.format_exc()}"
        print(error_msg)
        raise HTTPException(status_code=500, detail=f"Internal Server Error: {str(e)}")

@router.delete("/template/delete/{template_id}")
def delete_template(template_id: int, db: Session = Depends(get_db)):
    template = db.query(Template).filter(Template.template_id == template_id).first()
    if not template:
        raise HTTPException(status_code=404, detail="Template not found")
    
    # 檢查是否有任務引用
    task_count = db.query(Task).filter(Task.template_id == template_id).count()
    if task_count > 0:
        raise HTTPException(status_code=400, detail="Template is being used by tasks")
        
    db.delete(template)
    db.commit()
    return {"message": "Template deleted"}

# --- 任務分配 ---
@router.get("/rms/label-groups")
async def get_rms_label_groups():
    try:
        return await fetch_rms_label_groups()
    except IntegrationError as e:
        raise HTTPException(status_code=503, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=502, detail=str(e))


@router.post("/task/assign", response_model=TaskOut)
def assign_task(task_in: TaskCreate, db: Session = Depends(get_db), current_user: User = Depends(get_current_admin)):
    try:
        # 1. 創建任務
        task = Task(
            task_name=task_in.task_name,
            template_id=task_in.template_id,
            target_user_id=task_in.target_user_id,
            task_image=task_in.task_image, # 新增
            deadline=task_in.deadline,
            priority=task_in.priority,
            task_desc=task_in.task_desc,
            assign_user_id=current_user.user_id,
            status=0
        )
        db.add(task)
        db.commit()
        db.refresh(task)
        
        # 2. 獲取完整對象（包含關聯）
        return db.query(Task).filter(Task.task_id == task.task_id).first()
    except Exception as e:
        db.rollback()
        import traceback
        print(f"Assign Task Error: {str(e)}")
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/task/assign_bulk", response_model=TaskAssignBulkResult)
async def assign_task_bulk(
    request: Request,
    task_in: TaskAssignBulkRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_admin),
):
    try:
        external_token = request.headers.get("x-external-token") or request.headers.get("x-external-access-token")
        selected_names = set([str(x).strip() for x in (task_in.selected_user_names or []) if str(x).strip()])
        name_level_map = {}

        if task_in.selected_tag_keys:
            payload = await fetch_rms_label_groups()
            groups = payload if isinstance(payload, list) else (
                payload.get("items") if isinstance(payload, dict) and isinstance(payload.get("items"), list) else
                payload.get("groups") if isinstance(payload, dict) and isinstance(payload.get("groups"), list) else
                []
            )
            label_map = {}
            for g in groups:
                if not isinstance(g, dict):
                    continue
                gname = str(g.get("name") or g.get("groupName") or "").strip()
                labels = g.get("labels") if isinstance(g.get("labels"), list) else []
                for l in labels:
                    if not isinstance(l, dict):
                        continue
                    lname = str(l.get("name") or l.get("labelName") or "").strip()
                    key = f"{gname}::{lname}" if gname and lname else None
                    employees = l.get("employees") if isinstance(l.get("employees"), list) else []
                    if key:
                        label_map[key] = [str(e).strip() for e in employees if str(e).strip()]
                    if lname:
                        label_map.setdefault(lname, [])
                        label_map[lname].extend([str(e).strip() for e in employees if str(e).strip()])

            for k in task_in.selected_tag_keys:
                if k in label_map:
                    expanded = label_map[k]
                    selected_names.update(expanded)
                    if k in ("4P", "4PB", "4PC", "5M", "6M"):
                        for n in expanded:
                            if n and n not in name_level_map:
                                name_level_map[n] = k

        selected_names = set([x for x in selected_names if x])
        if not selected_names:
            return {"created": 0, "skipped_not_found": []}

        skipped_not_found: List[str] = []
        target_users: List[User] = []

        for name in sorted(selected_names):
            try:
                local_user = (
                    db.query(User)
                    .filter(
                        or_(
                            func.lower(User.nickname) == name.lower(),
                            func.lower(User.username) == name.lower(),
                        )
                    )
                    .first()
                )
                if local_user:
                    local_user.status = 1
                    if name in name_level_map and not (getattr(local_user, "level", None) or "").strip():
                        local_user.level = name_level_map[name]
                    db.commit()
                    db.refresh(local_user)
                    target_users.append(local_user)
                    continue

                res = await search_account_users(keyword=name, skip=0, limit=20, access_token=external_token)
                items = res.get("items") or []
                if not items:
                    skipped_not_found.append(name)
                    continue
                chosen = pick_best_account_user(name, items)
                if not chosen:
                    skipped_not_found.append(name)
                    continue
                norm = normalize_account_user(chosen)
                account_id = (norm.get("userId") or "").strip() or None
                display_name = (norm.get("userName") or "").strip() or name
                username = display_name

                attempt = 0
                while True:
                    try:
                        user = None
                        if account_id:
                            user = db.query(User).filter(User.omeuser_id == account_id).first()
                        if not user:
                            user = db.query(User).filter(User.username == username).first()
                        if not user:
                            email = (norm.get("email") or "").strip() or None
                            if email and "@" not in email:
                                email = None
                            user = User(
                                username=username,
                                omeuser_id=account_id,
                                nickname=display_name,
                                email=email,
                                role=0,
                                status=1,
                                oidc_openid=f"jit:{account_id or username}",
                                hashed_password="",
                            )
                            db.add(user)
                        else:
                            user.status = 1
                            if account_id and not (getattr(user, "omeuser_id", None) or "").strip():
                                user.omeuser_id = account_id
                            if display_name and not user.nickname:
                                user.nickname = display_name
                            if norm.get("email") and not user.email:
                                email = (str(norm.get("email") or "")).strip()
                                if email and "@" in email:
                                    user.email = email
                        if name in name_level_map and not (getattr(user, "level", None) or "").strip():
                            user.level = name_level_map[name]
                        db.commit()
                        db.refresh(user)
                        target_users.append(user)
                        break
                    except IntegrityError:
                        db.rollback()
                        existing = None
                        if account_id:
                            existing = db.query(User).filter(User.omeuser_id == account_id).first()
                        if not existing:
                            existing = db.query(User).filter(User.username == username).first()
                        if not existing:
                            raise
                        user = existing
                        if name in name_level_map and not (getattr(user, "level", None) or "").strip():
                            user.level = name_level_map[name]
                            db.commit()
                            db.refresh(user)
                        target_users.append(user)
                        break
                    except OperationalError as e:
                        db.rollback()
                        code = None
                        try:
                            code = int(getattr(getattr(e, "orig", None), "args", [None])[0])
                        except Exception:
                            code = None
                        if code in (1205, 1213) and attempt < 2:
                            attempt += 1
                            await asyncio.sleep(0.2 * attempt)
                            continue
                        raise
            except IntegrationError:
                raise
            except SQLAlchemyError:
                db.rollback()
                skipped_not_found.append(name)
            except Exception:
                skipped_not_found.append(name)

        unique_user_ids = []
        seen = set()
        for u in target_users:
            if u.user_id in seen:
                continue
            seen.add(u.user_id)
            unique_user_ids.append(u.user_id)

        tasks = []
        for uid in unique_user_ids:
            tasks.append(Task(
                task_name=task_in.task_name,
                template_id=task_in.template_id,
                target_user_id=uid,
                task_image=task_in.task_image,
                deadline=task_in.deadline,
                priority=task_in.priority,
                task_desc=task_in.task_desc,
                assign_user_id=current_user.user_id,
                status=0,
            ))

        if tasks:
            db.add_all(tasks)
        attempt = 0
        while True:
            try:
                db.commit()
                break
            except OperationalError as e:
                db.rollback()
                code = None
                try:
                    code = int(getattr(getattr(e, "orig", None), "args", [None])[0])
                except Exception:
                    code = None
                if code in (1205, 1213) and attempt < 2:
                    attempt += 1
                    await asyncio.sleep(0.2 * attempt)
                    if tasks:
                        db.add_all(tasks)
                    continue
                raise
        return {"created": len(tasks), "skipped_not_found": skipped_not_found}
    except IntegrationError as e:
        db.rollback()
        raise HTTPException(status_code=503, detail=str(e))
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/task/list", response_model=TaskPage)
def get_all_tasks(
    skip: int = 0,
    limit: int = 10,
    db: Session = Depends(get_db)
):
    query = db.query(Task).options(
        joinedload(Task.template),
        joinedload(Task.assign_user),
        joinedload(Task.target_user),
        joinedload(Task.form_data)
    )
    total = query.count()
    items = query.order_by(Task.create_time.desc()).offset(skip).limit(limit).all()
    return {"items": items, "total": total}


@router.get("/task/group_list", response_model=TaskGroupPage)
def get_task_groups(
    template_id: Optional[int] = None,
    task_name_keyword: Optional[str] = None,
    skip: int = 0,
    limit: int = 10,
    db: Session = Depends(get_db)
):
    def encode_task_key(payload: dict) -> str:
        raw = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
        return base64.urlsafe_b64encode(raw).decode("utf-8").rstrip("=")

    base_query = (
        db.query(
            func.min(Task.task_id).label("task_id"),
            Task.task_name.label("task_name"),
            func.min(Task.create_time).label("publish_time"),
            Task.priority.label("priority"),
            Task.deadline.label("deadline"),
            Task.assign_user_id.label("assign_user_id"),
            Task.template_id.label("template_id"),
        )
        .group_by(Task.task_name, Task.deadline, Task.assign_user_id, Task.template_id, Task.priority)
    )
    if template_id:
        base_query = base_query.filter(Task.template_id == template_id)
    if task_name_keyword and str(task_name_keyword).strip():
        kw = f"%{str(task_name_keyword).strip()}%"
        base_query = base_query.filter(Task.task_name.like(kw))
    total = base_query.count()
    rows = (
        base_query.order_by(func.min(Task.create_time).desc())
        .offset(skip)
        .limit(limit)
        .all()
    )

    items = []
    for r in rows:
        deadline = r.deadline
        if isinstance(deadline, str):
            try:
                deadline = datetime.fromisoformat(deadline.replace("Z", "+00:00"))
            except Exception:
                deadline = datetime.fromisoformat(deadline.replace("Z", ""))

        publish_time = r.publish_time
        if isinstance(publish_time, str):
            try:
                publish_time = datetime.fromisoformat(publish_time.replace("Z", "+00:00"))
            except Exception:
                publish_time = datetime.fromisoformat(publish_time.replace("Z", ""))

        task_key = encode_task_key(
            {
                "template_id": int(r.template_id),
                "assign_user_id": int(r.assign_user_id),
                "task_name": str(r.task_name),
                "deadline": deadline.isoformat() if isinstance(deadline, datetime) else str(r.deadline),
                "priority": int(r.priority),
            }
        )
        items.append(
            {
                "task_key": task_key,
                "task_id": int(r.task_id),
                "task_name": str(r.task_name),
                "publish_time": publish_time,
                "priority": int(r.priority),
            }
        )

    return {"items": items, "total": int(total or 0)}


@router.get("/task/group_items", response_model=TaskListPage)
def get_task_group_items(
    task_key: str,
    user_keyword: Optional[str] = None,
    completion_time_start: Optional[datetime] = None,
    completion_time_end: Optional[datetime] = None,
    skip: int = 0,
    limit: int = 50,
    db: Session = Depends(get_db)
):
    def decode_task_key(key: str) -> dict:
        pad = "=" * (-len(key) % 4)
        raw = base64.urlsafe_b64decode((key + pad).encode("utf-8"))
        return json.loads(raw.decode("utf-8"))

    def parse_dt(value: str) -> datetime:
        s = str(value)
        try:
            return datetime.fromisoformat(s.replace("Z", "+00:00")).replace(tzinfo=None)
        except Exception:
            return datetime.fromisoformat(s.replace("Z", "")).replace(tzinfo=None)

    try:
        payload = decode_task_key(task_key)
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid task_key")

    try:
        template_id = int(payload.get("template_id"))
        assign_user_id = int(payload.get("assign_user_id"))
        task_name = str(payload.get("task_name"))
        deadline = parse_dt(payload.get("deadline"))
        priority = int(payload.get("priority"))
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid task_key payload")

    query = (
        db.query(Task)
        .options(
            selectinload(Task.template).load_only(
                Template.template_id,
                Template.template_name,
                Template.model_type,
                Template.status,
                Template.tag,
            ),
            selectinload(Task.target_user).load_only(User.user_id, User.username, User.nickname),
            selectinload(Task.form_data).load_only(FormData.data_id, FormData.form_data, FormData.status),
        )
        .filter(Task.template_id == template_id)
        .filter(Task.assign_user_id == assign_user_id)
        .filter(Task.task_name == task_name)
        .filter(Task.deadline == deadline)
        .filter(Task.priority == priority)
    )
    if user_keyword and str(user_keyword).strip():
        kw = f"%{str(user_keyword).strip()}%"
        query = query.join(User, Task.target_user_id == User.user_id).filter(
            or_(User.nickname.like(kw), User.username.like(kw))
        )
    if completion_time_start or completion_time_end:
        query = query.filter(Task.update_time.isnot(None))
        if completion_time_start:
            query = query.filter(Task.update_time >= completion_time_start)
        if completion_time_end:
            query = query.filter(Task.update_time <= completion_time_end)
    total = query.count()
    items = (
        query.order_by(
            case((Task.update_time.is_(None), 1), else_=0).asc(),
            Task.update_time.desc(),
            Task.create_time.desc(),
        )
        .offset(skip)
        .limit(limit)
        .all()
    )
    return {"items": items, "total": total}

@router.get("/task/export")
def export_tasks(
    template_id: Optional[int] = None,
    task_name_keyword: Optional[str] = None,
    db: Session = Depends(get_db)
):
    # 查詢所有任務，並關聯模板、分配者和接收者
    query = db.query(Task).options(
        joinedload(Task.template),
        joinedload(Task.assign_user),
        joinedload(Task.target_user)
    )
    if template_id:
        query = query.filter(Task.template_id == template_id)
    if task_name_keyword and str(task_name_keyword).strip():
        kw = f"%{str(task_name_keyword).strip()}%"
        query = query.filter(Task.task_name.like(kw))
    tasks = query.all()
    
    # 準備數據
    data = []
    for task in tasks:
        status_map = {0: '待完成', 1: '已完成', 2: '逾期', 3: '已取消'}
        priority_map = {0: '低', 1: '中', 2: '高'}
        
        data.append({
            "任務ID": task.task_id,
            "任務名稱": task.task_name,
            "模板名稱": task.template.template_name if task.template else "未知",
            "分配人": task.assign_user.nickname or task.assign_user.username if task.assign_user else "未知",
            "接收人": task.target_user.nickname or task.target_user.username if task.target_user else "未知",
            "發佈時間": task.create_time.strftime("%Y-%m-%d %H:%M:%S") if task.create_time else "",
            "截止日期": task.deadline.strftime("%Y-%m-%d %H:%M:%S") if task.deadline else "",
            "優先級": priority_map.get(task.priority, "中"),
            "狀態": status_map.get(task.status, "待完成"),
            "任務描述": task.task_desc or "",
            "參考圖片": task.task_image or ""
        })
    
    # 轉換為 DataFrame
    df = pd.DataFrame(data)
    
    # 將 DataFrame 寫入內存中的 Excel 文件
    output = io.BytesIO()
    with pd.ExcelWriter(output, engine='openpyxl') as writer:
        df.to_excel(writer, index=False, sheet_name='任務列表')
    
    output.seek(0)
    
    # 返回流式響應
    return StreamingResponse(
        output,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f"attachment; filename=tasks_export.xlsx"}
    )
