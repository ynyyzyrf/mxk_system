-- 添加 tag 字段到 sys_template 表
-- 使用方法：在 MySQL 中执行此脚本

USE model_library;

-- 检查并添加 tag 字段
ALTER TABLE sys_template 
ADD COLUMN IF NOT EXISTS tag VARCHAR(20) NULL COMMENT '标签：道、法、术、器、势'
AFTER template_icon;

-- 验证字段已添加
DESCRIBE sys_template;
