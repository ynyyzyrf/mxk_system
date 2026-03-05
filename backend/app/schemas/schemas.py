from pydantic import BaseModel, EmailStr
from typing import List, Optional, Any
from datetime import datetime

class Token(BaseModel):
    access_token: str
    refresh_token: Optional[str] = None
    token_type: str = "bearer"

class ExternalTokenLoginRequest(BaseModel):
    external_access_token: str

class RefreshTokenRequest(BaseModel):
    refresh_token: str

# --- 用戶相關 ---
class UserBase(BaseModel):
    username: str
    omeuser_id: Optional[str] = None
    nickname: Optional[str] = None
    email: Optional[EmailStr] = None
    role: int
    status: int
    ecosystem: Optional[str] = None
    superior: Optional[str] = None
    level: Optional[str] = None

class UserCreate(UserBase):
    oidc_openid: str

class UserUpdate(BaseModel):
    nickname: Optional[str] = None
    email: Optional[EmailStr] = None
    role: Optional[int] = None
    status: Optional[int] = None
    ecosystem: Optional[str] = None
    superior: Optional[str] = None
    level: Optional[str] = None
    omeuser_id: Optional[str] = None

class UserOut(UserBase):
    email: Optional[str] = None
    user_id: int
    create_time: datetime
    update_time: Optional[datetime] = None

    class Config:
        from_attributes = True

class UserPage(BaseModel):
    items: List[UserOut]
    total: int

class FieldBase(BaseModel):
    field_name: str
    field_type: str
    field_desc: Optional[str] = None
    field_options: Optional[str] = None # JSON string
    is_default: int = 0

class FieldCreate(FieldBase):
    pass

class FieldUpdate(BaseModel):
    field_name: Optional[str] = None
    field_type: Optional[str] = None
    field_desc: Optional[str] = None
    field_options: Optional[str] = None
    is_default: Optional[int] = None

class FieldOut(FieldBase):
    field_id: int
    create_time: datetime
    update_time: Optional[datetime] = None
    related_templates: Optional[List[str]] = [] # 新增：關聯的模板名稱列表

    class Config:
        from_attributes = True

# --- 字段組相關 ---
class FieldGroupBase(BaseModel):
    group_name: str
    group_desc: Optional[str] = None

class FieldGroupCreate(FieldGroupBase):
    field_ids: List[int]

class FieldGroupUpdate(BaseModel):
    group_name: Optional[str] = None
    group_desc: Optional[str] = None
    field_ids: Optional[List[int]] = None

class FieldGroupOut(FieldGroupBase):
    group_id: int
    create_time: datetime
    update_time: Optional[datetime] = None
    items: List[FieldOut] = [] # 明確指定類型為 FieldOut

    class Config:
        from_attributes = True

# --- 模板相關 ---
class TemplateSectionBase(BaseModel):
    section_name: str
    sort: int = 0

class TemplateSectionOut(TemplateSectionBase):
    section_id: int
    class Config:
        from_attributes = True

class TemplateFieldBase(BaseModel):
    field_id: int
    sort: int = 0
    is_required: int = 0
    section_id: Optional[int] = None # 新增：所屬分組ID
    section_name: Optional[str] = None

class TemplateFieldOut(TemplateFieldBase):
    field: FieldOut
    class Config:
        from_attributes = True

class TemplateBase(BaseModel):
    template_name: str
    template_desc: Optional[str] = None
    template_icon: Optional[str] = None
    model_type: int = 0
    model_config_json: Optional[str] = None
    status: int = 0

class TemplateCreate(TemplateBase):
    fields: List[TemplateFieldBase]
    sections: Optional[List[TemplateSectionBase]] = [] # 新增：分組定義

class TemplateUpdate(BaseModel):
    template_name: Optional[str] = None
    template_desc: Optional[str] = None
    template_icon: Optional[str] = None
    model_type: Optional[int] = None
    model_config_json: Optional[str] = None
    status: Optional[int] = None
    fields: Optional[List[TemplateFieldBase]] = None
    sections: Optional[List[TemplateSectionBase]] = None # 新增：分組定義

class TemplateOut(TemplateBase):
    template_id: int
    use_count: int
    raw_xml: Optional[str] = None # 用於存放解壓後的原始 XML
    create_time: datetime
    update_time: Optional[datetime] = None
    fields: List[TemplateFieldOut]
    sections: List[TemplateSectionOut] = [] # 新增：分組列表

    class Config:
        from_attributes = True

# --- 表單數據相關 ---
class FormDataBase(BaseModel):
    task_id: int
    form_data: str # JSON string
    status: int = 0

class FormDataCreate(FormDataBase):
    pass

class FormDataOut(FormDataBase):
    data_id: int
    user_id: int
    create_time: datetime
    update_time: Optional[datetime] = None

    class Config:
        from_attributes = True

# --- 任務相關 ---
class TaskBase(BaseModel):
    task_name: str
    template_id: int
    target_user_id: int
    task_image: Optional[str] = None # 新增字段
    deadline: datetime
    priority: int = 1
    task_desc: Optional[str] = None
    status: int = 0

class TaskCreate(TaskBase):
    pass

class TaskAssignBulkRequest(BaseModel):
    task_name: str
    template_id: int
    deadline: datetime
    priority: int = 1
    task_desc: Optional[str] = None
    task_image: Optional[str] = None
    selected_tag_keys: List[str] = []
    selected_user_names: List[str] = []

class TaskAssignBulkResult(BaseModel):
    created: int
    skipped_not_found: List[str] = []

class TaskUpdate(BaseModel):
    status: Optional[int] = None

class TaskOut(TaskBase):
    task_id: int
    assign_user_id: int
    create_time: datetime
    update_time: Optional[datetime] = None
    template: Optional[TemplateOut] = None
    target_user: Optional[UserOut] = None
    form_data: Optional[FormDataOut] = None

    class Config:
        from_attributes = True

class TaskPage(BaseModel):
    items: List[TaskOut]
    total: int

class AccountUserOut(BaseModel):
    userId: Optional[str] = None
    userName: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None

class AccountUserPage(BaseModel):
    items: List[AccountUserOut]
    total: int
