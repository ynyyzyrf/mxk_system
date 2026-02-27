import pymysql
import os
from dotenv import load_dotenv
from sqlalchemy import create_engine, text

load_dotenv()

db_url = os.getenv("DATABASE_URL")
print(f"Testing connection to: {db_url}")

try:
    engine = create_engine(db_url)
    with engine.connect() as connection:
        result = connection.execute(text("SHOW TABLES;"))
        tables = [row[0] for row in result]
        print(f"Connection successful! Tables found: {tables}")
        
        if 'sys_user' in tables:
            res = connection.execute(text("SELECT username, role FROM sys_user;"))
            users = [f"{row[0]}({row[1]})" for row in res]
            print(f"Users in DB: {users}")
        else:
            print("sys_user table NOT found!")
            
except Exception as e:
    print(f"Connection failed: {e}")
