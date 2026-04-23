-- 模型庫 V2.0 系統數據庫建表腳本

CREATE DATABASE IF NOT EXISTS model_library DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci;
USE model_library;

-- 1. 用戶表 (sys_user)
CREATE TABLE IF NOT EXISTS sys_user (
    user_id BIGINT AUTO_INCREMENT PRIMARY KEY COMMENT '用戶ID',
    username VARCHAR(50) NOT NULL UNIQUE COMMENT '用戶名（OIDC賬號）',
    nickname VARCHAR(50) COMMENT '用戶暱稱',
    email VARCHAR(100) COMMENT '郵箱',
    role TINYINT NOT NULL DEFAULT 0 COMMENT '角色（0-普通用戶，1-管理員）',
    status TINYINT NOT NULL DEFAULT 1 COMMENT '狀態（0-禁用，1-活躍）',
    oidc_openid VARCHAR(100) NOT NULL UNIQUE COMMENT 'OIDC開放ID',
    create_time DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '創建時間',
    update_time DATETIME ON UPDATE CURRENT_TIMESTAMP COMMENT '更新時間'
) ENGINE=InnoDB COMMENT='用戶表';

-- 2. 自定義字段表 (sys_field)
CREATE TABLE IF NOT EXISTS sys_field (
    field_id BIGINT AUTO_INCREMENT PRIMARY KEY COMMENT '字段ID',
    field_name VARCHAR(50) NOT NULL UNIQUE COMMENT '字段名稱',
    field_type VARCHAR(20) NOT NULL COMMENT '字段類型（text/number/select/cascader/date/attachment等）',
    field_desc VARCHAR(200) COMMENT '字段描述',
    field_options TEXT COMMENT '下拉/級聯選項（JSON格式）',
    is_default TINYINT NOT NULL DEFAULT 0 COMMENT '是否系統默認（0-否，1-是）',
    create_user BIGINT COMMENT '創建人ID',
    create_time DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '創建時間',
    update_time DATETIME ON UPDATE CURRENT_TIMESTAMP COMMENT '更新時間'
) ENGINE=InnoDB COMMENT='自定義字段表';

-- 3. 模板表 (sys_template)
CREATE TABLE IF NOT EXISTS sys_template (
    template_id BIGINT AUTO_INCREMENT PRIMARY KEY COMMENT '模板ID',
    template_name VARCHAR(100) NOT NULL COMMENT '模板名稱',
    template_desc VARCHAR(200) COMMENT '模板描述',
    template_icon VARCHAR(200) COMMENT '模板圖標URL',
    tag VARCHAR(20) COMMENT '標籤：道、法、術、器、勢',
    model_type TINYINT NOT NULL DEFAULT 0 COMMENT '模型類型（0-寫死模型，1-通用模型）',
    model_config TEXT COMMENT '模型配置（JSON格式）',
    status TINYINT NOT NULL DEFAULT 0 COMMENT '狀態（0-草稿，1-已發布）',
    use_count INT DEFAULT 0 COMMENT '使用次數',
    create_user BIGINT COMMENT '創建人ID',
    create_time DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '創建時間',
    update_time DATETIME ON UPDATE CURRENT_TIMESTAMP COMMENT '更新時間'
) ENGINE=InnoDB COMMENT='模板表';

-- 4. 模板字段關聯表 (sys_template_field)
CREATE TABLE IF NOT EXISTS sys_template_field (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    template_id BIGINT NOT NULL COMMENT '模板ID',
    field_id BIGINT NOT NULL COMMENT '字段ID',
    sort INT DEFAULT 0 COMMENT '排序',
    is_required TINYINT DEFAULT 0 COMMENT '是否必填（0-否，1-是）',
    FOREIGN KEY (template_id) REFERENCES sys_template(template_id) ON DELETE CASCADE,
    FOREIGN KEY (field_id) REFERENCES sys_field(field_id) ON DELETE CASCADE
) ENGINE=InnoDB COMMENT='模板字段關聯表';

-- 5. 任務表 (sys_task)
CREATE TABLE IF NOT EXISTS sys_task (
    task_id BIGINT AUTO_INCREMENT PRIMARY KEY COMMENT '任務ID',
    task_name VARCHAR(100) NOT NULL COMMENT '任務名稱',
    template_id BIGINT NOT NULL COMMENT '模板ID',
    assign_user_id BIGINT NOT NULL COMMENT '分配人ID',
    target_user_id BIGINT NOT NULL COMMENT '目標用戶ID',
    deadline DATETIME NOT NULL COMMENT '截止日期',
    priority TINYINT NOT NULL DEFAULT 1 COMMENT '優先級（0-低，1-中，2-高）',
    task_desc TEXT COMMENT '任務描述',
    status TINYINT NOT NULL DEFAULT 0 COMMENT '狀態（0-待完成，1-已完成，2-逾期，3-已取消）',
    create_time DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '創建時間',
    update_time DATETIME ON UPDATE CURRENT_TIMESTAMP COMMENT '更新時間',
    FOREIGN KEY (template_id) REFERENCES sys_template(template_id),
    FOREIGN KEY (assign_user_id) REFERENCES sys_user(user_id),
    FOREIGN KEY (target_user_id) REFERENCES sys_user(user_id)
) ENGINE=InnoDB COMMENT='任務表';

-- 6. 表單數據表 (sys_form_data)
CREATE TABLE IF NOT EXISTS sys_form_data (
    data_id BIGINT AUTO_INCREMENT PRIMARY KEY COMMENT '數據ID',
    task_id BIGINT NOT NULL COMMENT '任務ID',
    user_id BIGINT NOT NULL COMMENT '填寫用戶ID',
    form_data TEXT NOT NULL COMMENT '表單數據（JSON格式）',
    status TINYINT NOT NULL DEFAULT 0 COMMENT '狀態（0-暫存，1-已提交）',
    create_time DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '創建時間',
    update_time DATETIME ON UPDATE CURRENT_TIMESTAMP COMMENT '更新時間',
    FOREIGN KEY (task_id) REFERENCES sys_task(task_id),
    FOREIGN KEY (user_id) REFERENCES sys_user(user_id)
) ENGINE=InnoDB COMMENT='表單數據表';

-- 7. 模型生成記錄表 (sys_model_record)
CREATE TABLE IF NOT EXISTS sys_model_record (
    record_id BIGINT AUTO_INCREMENT PRIMARY KEY COMMENT '記錄ID',
    data_id BIGINT NOT NULL COMMENT '表單數據ID',
    model_type TINYINT NOT NULL COMMENT '模型類型',
    model_url VARCHAR(200) COMMENT '模型導出文件URL',
    create_time DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '生成時間',
    FOREIGN KEY (data_id) REFERENCES sys_form_data(data_id)
) ENGINE=InnoDB COMMENT='模型生成記錄表';

-- 初始數據
INSERT INTO sys_user (username, nickname, role, status, oidc_openid) VALUES ('MAG.H', 'MAG.H', 1, 1, 'mag_h_openid');

INSERT INTO sys_field (field_name, field_type, field_desc, is_default) VALUES 
('姓名', 'text', '系統默認姓名', 1),
('手機', 'text', '系統默認手機', 1),
('郵箱', 'text', '系統默認郵箱', 1);
