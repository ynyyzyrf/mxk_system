from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from sqlalchemy.orm import Session, selectinload
from typing import List
import os
import uuid
import shutil
from app.core.database import get_db
from app.models.models import User, Task, FormData, Template, TemplateField
from app.schemas.schemas import TaskOut, FormDataCreate, FormDataOut
from app.api.deps import get_current_user
from app.utils.drawio import extract_raw_xml

router = APIRouter(dependencies=[Depends(get_current_user)])

@router.post("/upload")
async def upload_file(file: UploadFile = File(...)):
    """文件上傳接口"""
    # 確保目錄存在
    if not os.path.exists("uploads"):
        os.makedirs("uploads")
    
    # 生成唯一文件名
    file_extension = os.path.splitext(file.filename)[1]
    unique_filename = f"{uuid.uuid4()}{file_extension}"
    file_path = os.path.join("uploads", unique_filename)
    
    # 保存文件
    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
    
    # 返回訪問路徑
    return {"url": f"/uploads/{unique_filename}"}

def process_task_template_raw_xml(task: Task):
    """輔助函數：如果任務模板是畫布類型，提取其原始 XML"""
    if task and task.template and task.template.model_type == 2:
        task.template.raw_xml = extract_raw_xml(task.template.model_config_json)
    return task

@router.get("/task/list", response_model=List[TaskOut])
def get_my_tasks(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    tasks = db.query(Task).filter(Task.target_user_id == current_user.user_id).all()
    for t in tasks:
        process_task_template_raw_xml(t)
    return tasks

@router.get("/task/detail/{task_id}", response_model=TaskOut)
def get_task_detail(task_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    task = db.query(Task).options(
        selectinload(Task.template).selectinload(Template.sections),
        selectinload(Task.template).selectinload(Template.fields).selectinload(TemplateField.field),
        selectinload(Task.form_data),
    ).filter(Task.task_id == task_id, Task.target_user_id == current_user.user_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")

    if task.template:
        for tf in task.template.fields:
            if tf.field and not hasattr(tf.field, "related_templates"):
                setattr(tf.field, "related_templates", [])
    return process_task_template_raw_xml(task)

@router.post("/form/save", response_model=FormDataOut)
def save_form_data(data_in: FormDataCreate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    # 檢查任務是否存在且屬於該用戶
    task = db.query(Task).filter(Task.task_id == data_in.task_id, Task.target_user_id == current_user.user_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    
    # 檢查是否已有數據
    form_data = db.query(FormData).filter(FormData.task_id == data_in.task_id, FormData.user_id == current_user.user_id).first()
    if form_data:
        form_data.form_data = data_in.form_data
        form_data.status = data_in.status
    else:
        form_data = FormData(
            task_id=data_in.task_id,
            user_id=current_user.user_id,
            form_data=data_in.form_data,
            status=data_in.status
        )
        db.add(form_data)
    
    # 如果提交，更新任務狀態
    if data_in.status == 1:
        task.status = 1
    
    db.commit()
    db.refresh(form_data)
    return form_data

@router.post("/model/generate")
def generate_model(task_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    # 模擬模型生成邏輯
    task = db.query(Task).filter(Task.task_id == task_id, Task.target_user_id == current_user.user_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    
    form_data = db.query(FormData).filter(FormData.task_id == task_id, FormData.user_id == current_user.user_id).first()
    if not form_data:
        raise HTTPException(status_code=400, detail="Form data not found")
    
    # 這裏根據 task.template.model_type 和 model_config 進行填充邏輯
    # 暫時返回填充後的數據預覽
    return {
        "template_name": task.template.template_name,
        "model_type": task.template.model_type,
        "filled_data": form_data.form_data,
        "preview_url": f"/previews/{task_id}.png"
    }
