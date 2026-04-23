from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Text, BigInteger
from sqlalchemy.dialects.mysql import TINYINT, LONGTEXT
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.core.database import Base

class User(Base):
    __tablename__ = "sys_user"
    user_id = Column(BigInteger, primary_key=True, index=True)
    username = Column(String(50), unique=True, nullable=False)
    omeuser_id = Column(String(64), unique=True)
    nickname = Column(String(50))
    email = Column(String(100))
    role = Column(TINYINT, default=0)  # 0-普通用戶, 1-管理員
    status = Column(TINYINT, default=1) # 0-禁用, 1-活躍
    oidc_openid = Column(String(100), unique=True, nullable=False)
    ecosystem = Column(String(100))
    superior = Column(String(50))
    level = Column(String(10))
    hashed_password = Column(String(100))
    create_time = Column(DateTime, server_default=func.now())
    update_time = Column(DateTime, onupdate=func.now())

class Field(Base):
    __tablename__ = "sys_field"
    field_id = Column(BigInteger, primary_key=True, index=True)
    field_name = Column(String(50), unique=True, nullable=False)
    field_type = Column(String(20), nullable=False)
    field_desc = Column(String(200))
    field_options = Column(Text) # JSON string
    is_default = Column(TINYINT, default=0)
    create_user = Column(BigInteger)
    create_time = Column(DateTime, server_default=func.now())
    update_time = Column(DateTime, onupdate=func.now())

class Template(Base):
    __tablename__ = "sys_template"
    template_id = Column(BigInteger, primary_key=True, index=True)
    template_name = Column(String(100), nullable=False)
    template_desc = Column(String(200))
    template_icon = Column(String(200))
    tag = Column(String(20), nullable=True) # 標簽：道、法、術、器、勢
    model_type = Column(TINYINT, default=0) # 0-寫死, 1-通用
    model_config_json = Column("model_config", LONGTEXT) # 支持大型畫布數據
    status = Column(TINYINT, default=0) # 0-草稿, 1-已發布
    use_count = Column(Integer, default=0)
    create_user = Column(BigInteger)
    create_time = Column(DateTime, server_default=func.now())
    update_time = Column(DateTime, onupdate=func.now())

    fields = relationship("TemplateField", back_populates="template", cascade="all, delete-orphan")
    sections = relationship("TemplateSection", back_populates="template", cascade="all, delete-orphan")

class TemplateSection(Base):
    __tablename__ = "sys_template_section"
    section_id = Column(BigInteger, primary_key=True, index=True)
    template_id = Column(BigInteger, ForeignKey("sys_template.template_id", ondelete="CASCADE"), nullable=False)
    section_name = Column(String(100), nullable=False)
    sort = Column(Integer, default=0)

    template = relationship("Template", back_populates="sections")
    fields = relationship("TemplateField", back_populates="section")

class TemplateField(Base):
    __tablename__ = "sys_template_field"
    id = Column(BigInteger, primary_key=True, index=True)
    template_id = Column(BigInteger, ForeignKey("sys_template.template_id", ondelete="CASCADE"), nullable=False)
    section_id = Column(BigInteger, ForeignKey("sys_template_section.section_id", ondelete="SET NULL"), nullable=True)
    field_id = Column(BigInteger, ForeignKey("sys_field.field_id", ondelete="CASCADE"), nullable=False)
    sort = Column(Integer, default=0)
    is_required = Column(TINYINT, default=0)

    template = relationship("Template", back_populates="fields")
    section = relationship("TemplateSection", back_populates="fields")
    field = relationship("Field")

class Task(Base):
    __tablename__ = "sys_task"
    task_id = Column(BigInteger, primary_key=True, index=True)
    task_name = Column(String(100), nullable=False)
    template_id = Column(BigInteger, ForeignKey("sys_template.template_id"), nullable=False)
    assign_user_id = Column(BigInteger, ForeignKey("sys_user.user_id"), nullable=False)
    target_user_id = Column(BigInteger, ForeignKey("sys_user.user_id"), nullable=False)
    deadline = Column(DateTime, nullable=False)
    priority = Column(TINYINT, default=1) # 0-低, 1-中, 2-高
    task_desc = Column(Text)
    task_image = Column(String(500))  # 新增：存儲任務參考圖片路徑
    status = Column(TINYINT, default=0) # 0-待完成, 1-已完成, 2-逾期, 3-已取消
    create_time = Column(DateTime, server_default=func.now())
    update_time = Column(DateTime, onupdate=func.now())

    template = relationship("Template")
    assign_user = relationship("User", foreign_keys=[assign_user_id])
    target_user = relationship("User", foreign_keys=[target_user_id])
    form_data = relationship("FormData", back_populates="task", uselist=False)

class FormData(Base):
    __tablename__ = "sys_form_data"
    data_id = Column(BigInteger, primary_key=True, index=True)
    task_id = Column(BigInteger, ForeignKey("sys_task.task_id"), nullable=False)
    user_id = Column(BigInteger, ForeignKey("sys_user.user_id"), nullable=False)
    form_data = Column(Text, nullable=False) # JSON string
    status = Column(TINYINT, default=0) # 0-暫存, 1-已提交
    create_time = Column(DateTime, server_default=func.now())
    update_time = Column(DateTime, onupdate=func.now())

    task = relationship("Task", back_populates="form_data")

class ModelRecord(Base):
    __tablename__ = "sys_model_record"
    record_id = Column(BigInteger, primary_key=True, index=True)
    data_id = Column(BigInteger, ForeignKey("sys_form_data.data_id"), nullable=False)
    model_type = Column(TINYINT, nullable=False)
    model_url = Column(String(200))
    create_time = Column(DateTime, server_default=func.now())

class FieldGroup(Base):
    __tablename__ = "sys_field_group"
    group_id = Column(BigInteger, primary_key=True, index=True)
    group_name = Column(String(100), nullable=False)
    group_desc = Column(String(200))
    create_time = Column(DateTime, server_default=func.now())
    update_time = Column(DateTime, onupdate=func.now())

    items = relationship("FieldGroupItem", back_populates="group", cascade="all, delete-orphan")

class FieldGroupItem(Base):
    __tablename__ = "sys_field_group_item"
    id = Column(BigInteger, primary_key=True, index=True)
    group_id = Column(BigInteger, ForeignKey("sys_field_group.group_id", ondelete="CASCADE"), nullable=False)
    field_id = Column(BigInteger, ForeignKey("sys_field.field_id", ondelete="CASCADE"), nullable=False)
    sort = Column(Integer, default=0)

    group = relationship("FieldGroup", back_populates="items")
    field = relationship("Field")
