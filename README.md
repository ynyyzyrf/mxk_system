# 模型庫 V2.0 系統 (Model Library System)

這是一個基於 Vue 3 和 FastAPI 開發的模型管理系統，支持自定義字段、表單填充及模型生成。

## 系統架構

- **前端**: Vue 3 + Element Plus + Vite
- **後端**: Python 3.8+ + FastAPI + SQLAlchemy
- **數據庫**: MySQL 5.7+
- **認證**: OIDC (第三方模擬)

## 目錄結構

- `backend/`: 後端代碼
- `frontend/`: 前端代碼
- `init.sql`: 數據庫初始化腳本

## 快速開始

### 1. 數據庫準備
使用 `init.sql` 在 MySQL 中創建數據庫並初始化表結構。

### 2. 後端啟動
```bash
cd backend
pip install -r requirements.txt
# 修改 app/core/database.py 中的數據庫連接字符串
uvicorn app.main:app --reload
```

### 3. 前端啟動
```bash
cd frontend
npm install
npm run dev
```

## 主要功能

- **管理員後臺**:
  - **系統設置**: 自定義字段，支持 7 種常用類型。
  - **模板管理**: 創建模板並關聯字段，支持「寫死」與「通用」兩種模型模式。
  - **用戶管理**: 角色切換與狀態控制。
  - **任務分配**: 發布表單給指定用戶。
- **用戶前臺**:
  - **任務列表**: 查看待辦任務。
  - **表單填寫**: 根據模板動態渲染組件，支持暫存。
  - **模型預覽**: 自動將填寫數據填充至模型中。

## 權限說明

- **管理員**: 可訪問後臺所有模塊及前臺任務。
- **普通用戶**: 僅可訪問前臺任務列表與填寫頁面。
