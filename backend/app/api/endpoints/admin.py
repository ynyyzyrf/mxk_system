import asyncio
from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File, Request
from sqlalchemy.orm import Session, joinedload
from typing import List, Optional
from app.core.database import get_db
from app.models.models import User, Field, Template, TemplateField, Task, FieldGroup, FieldGroupItem, TemplateSection
from app.schemas.schemas import (
    UserOut, UserUpdate, 
    FieldOut, FieldCreate, FieldUpdate,
    TemplateOut, TemplateCreate, TemplateUpdate,
    TaskOut, TaskCreate,
    FieldGroupOut, FieldGroupCreate, FieldGroupUpdate,
    TemplateSectionBase, TemplateSectionOut,
    TaskPage, UserPage,
    AccountUserPage, AccountUserOut,
    TaskAssignBulkRequest, TaskAssignBulkResult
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

router = APIRouter(dependencies=[Depends(get_current_admin)])

# --- 用戶管理 ---
@router.get("/user/list", response_model=UserPage)
def get_users(
    skip: int = 0,
    limit: int = 10,
    db: Session = Depends(get_db)
):
    query = db.query(User)
    total = query.count()
    items = query.order_by(User.create_time.desc()).offset(skip).limit(limit).all()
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
    
    # 查詢每個字段關聯的模板
    # 優化：可以先查詢出所有關聯關係，然後再內存中組裝，避免 N+1 查詢
    # 這里數據量不大，可以直接循環查詢或者使用 join
    
    for field in fields:
        # 查詢 sys_template_field 表，找到該 field_id 對應的所有 template_id
        # 然後 join sys_template 表獲取 template_name
        templates = db.query(Template.template_name)\
            .join(TemplateField, Template.template_id == TemplateField.template_id)\
            .filter(TemplateField.field_id == field.field_id)\
            .all()
        
        # templates 是一個列表的元組 [('模板A',), ('模板B',)]
        field.related_templates = [t[0] for t in templates]
        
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
@router.get("/template/list", response_model=List[TemplateOut])
def get_templates(db: Session = Depends(get_db)):
    templates = db.query(Template).all()
    # for t in templates:
    #     process_template_raw_xml(t)
    return templates

@router.get("/template/options", response_model=List[TemplateOut])
def get_template_options(db: Session = Depends(get_db)):
    """獲取所有模板的簡要信息（用於前端下拉框篩選）"""
    # 這裡復用 TemplateOut 模型，雖然會返回一些多餘字段，但對前端來說最方便
    # 實際查詢時只查必要的表，但為了 schemas 兼容，我們還是查所有
    # 如果性能敏感，可以定義一個新的 TemplateSimpleOut schema
    templates = db.query(Template).filter(Template.status != -1).all() # 假設 -1 是刪除狀態，或者查所有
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
    query = db.query(Task)
    total = query.count()
    items = query.order_by(Task.create_time.desc()).offset(skip).limit(limit).all()
    return {"items": items, "total": total}
