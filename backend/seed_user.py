from app.core.database import SessionLocal, engine, Base
from app.models import models
import uuid

# 確保表存在
Base.metadata.create_all(bind=engine)

db = SessionLocal()

# 檢查是否已存在 admin
admin = db.query(models.User).filter(models.User.username == 'admin').first()
if not admin:
    print('Creating admin user...')
    admin = models.User(
        username='admin',
        nickname='管理員',
        role=1,
        oidc_openid='mock_admin_openid_' + str(uuid.uuid4())[:8],
        status=1
    )
    db.add(admin)
else:
    print('Admin user already exists.')

# 檢查是否已存在 user
user = db.query(models.User).filter(models.User.username == 'user').first()
if not user:
    print('Creating normal user...')
    user = db.query(models.User).filter(models.User.username == 'user').first()
    user = models.User(
        username='user',
        nickname='普通用戶',
        role=0,
        oidc_openid='mock_user_openid_' + str(uuid.uuid4())[:8],
        status=1
    )
    db.add(user)
else:
    print('Normal user already exists.')

db.commit()
print('Users created/checked successfully.')
db.close()
