import sys
import os

# 將當前目錄添加到 python path，以便能導入 app 模塊
sys.path.append(os.getcwd())

from app.core.database import engine, Base
from app.models import models
from sqlalchemy import inspect, text

def init_tables():
    print(f"Connecting to database using: {engine.url}")
    try:
        inspector = inspect(engine)
        existing_tables = inspector.get_table_names()
        print(f"Existing tables: {existing_tables}")
        
        if "sys_field_group" in existing_tables:
            print("Table 'sys_field_group' already exists.")
        else:
            print("Table 'sys_field_group' does not exist. Creating...")
            
        print("Running create_all...")
        Base.metadata.create_all(bind=engine)
        print("create_all finished.")
        
        inspector = inspect(engine)
        if "sys_template_field" in inspector.get_table_names():
            cols = {c["name"] for c in inspector.get_columns("sys_template_field")}
            if "section_id" not in cols:
                with engine.begin() as conn:
                    conn.execute(text("ALTER TABLE sys_template_field ADD COLUMN section_id BIGINT NULL AFTER template_id"))
                    try:
                        conn.execute(text("CREATE INDEX idx_sys_template_field_section_id ON sys_template_field(section_id)"))
                    except Exception:
                        pass
                    try:
                        conn.execute(text("""ALTER TABLE sys_template_field
ADD CONSTRAINT fk_sys_template_field_section
FOREIGN KEY (section_id) REFERENCES sys_template_section(section_id)
ON DELETE SET NULL"""))
                    except Exception:
                        pass
                print("SUCCESS: Column 'sys_template_field.section_id' added.")

        # 再次檢查
        inspector = inspect(engine)
        if "sys_field_group" in inspector.get_table_names():
            print("SUCCESS: Table 'sys_field_group' created successfully!")
        else:
            print("ERROR: Table 'sys_field_group' was NOT created.")
            
    except Exception as e:
        print(f"CRITICAL ERROR: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    init_tables()
