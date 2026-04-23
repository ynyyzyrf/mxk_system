"""
数据库迁移脚本：为 sys_template 表添加 tag 字段
标签支持：道、法、术、器、势
"""
import pymysql
import os
from dotenv import load_dotenv

# 加载环境变量
load_dotenv()

def get_db_connection():
    """创建数据库连接"""
    # 从 DATABASE_URL 解析或使用默认配置
    database_url = os.getenv('DATABASE_URL', 'mysql+pymysql://root:password@localhost:3306/model_library?charset=utf8mb4')
    
    # 简单解析 URL（格式：mysql+pymysql://user:password@host:port/database）
    if database_url.startswith('mysql+pymysql://'):
        parts = database_url.replace('mysql+pymysql://', '').split('@')
        user_pass = parts[0].split(':')
        host_db = parts[1].split('/')
        host_port = host_db[0].split(':')
        
        connection = pymysql.connect(
            host=host_port[0],
            port=int(host_port[1]) if len(host_port) > 1 else 3306,
            user=user_pass[0],
            password=user_pass[1] if len(user_pass) > 1 else '',
            database=host_db[1].split('?')[0],
            charset='utf8mb4'
        )
    else:
        connection = pymysql.connect(
            host=os.getenv('DB_HOST', 'localhost'),
            port=int(os.getenv('DB_PORT', 3306)),
            user=os.getenv('DB_USER', 'root'),
            password=os.getenv('DB_PASSWORD', 'password'),
            database=os.getenv('DB_NAME', 'model_library'),
            charset='utf8mb4'
        )
    return connection

def add_tag_column():
    """添加 tag 字段到 sys_template 表"""
    connection = None
    try:
        connection = get_db_connection()
        cursor = connection.cursor()
        
        # 检查字段是否已存在
        cursor.execute("""
            SELECT COUNT(*) 
            FROM information_schema.COLUMNS 
            WHERE TABLE_SCHEMA = DATABASE() 
            AND TABLE_NAME = 'sys_template' 
            AND COLUMN_NAME = 'tag'
        """)
        
        exists = cursor.fetchone()[0]
        
        if exists:
            print("✓ tag 字段已存在，无需添加")
            return
        
        # 添加 tag 字段（在 template_icon 之后）
        cursor.execute("""
            ALTER TABLE sys_template 
            ADD COLUMN tag VARCHAR(20) NULL COMMENT '标签：道、法、术、器、势'
            AFTER template_icon
        """)
        
        connection.commit()
        print("✓ 成功添加 tag 字段到 sys_template 表")
        
    except Exception as e:
        print(f"✗ 添加字段失败: {e}")
        if connection:
            connection.rollback()
    finally:
        if connection:
            cursor.close()
            connection.close()

if __name__ == "__main__":
    print("开始数据库迁移...")
    add_tag_column()
    print("迁移完成！")
