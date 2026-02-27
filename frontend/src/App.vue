<template>
  <router-view />
</template>

<script setup lang="ts">
</script>

<style>
:root {
  --el-color-primary: #5856d6;
  --el-color-primary-light-3: #8a88e2;
  --el-color-primary-light-5: #acabed;
  --el-color-primary-light-7: #cdccf7;
  --el-color-primary-light-8: #deddfb;
  --el-color-primary-light-9: #efeffd;
  --el-color-primary-dark-2: #4645ab;
}

body {
  margin: 0;
  padding: 0;
  font-family: 'Helvetica Neue', Helvetica, 'PingFang SC', 'Hiragino Sans GB', 'Microsoft YaHei', '微软雅黑', Arial, sans-serif;
  background-color: #f8faff;
}

/* 統一卡片樣式 */
.el-card {
  border-radius: 12px !important;
  border: none !important;
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.03) !important;
}

.el-card__header {
  border-bottom: 1px solid #f0f0ff !important;
  padding: 16px 20px !important;
}

.card-header span {
  font-weight: 600;
  color: #1a1a1a;
}

/* 統一按鈕樣式 */
.el-button {
  border-radius: 8px !important;
  font-weight: 500 !important;
}

.el-button--primary:not(.is-link):not(.is-text) {
  background-color: #5856d6 !important;
  border-color: #5856d6 !important;
  color: #ffffff !important;
}

.el-button--primary:not(.is-link):not(.is-text) span {
  color: #ffffff !important;
}

.el-button--primary:not(.is-link):not(.is-text):hover {
  background-color: #4846c6 !important;
  border-color: #4846c6 !important;
}

.el-button--primary.is-link, .el-button--primary.is-text {
  color: #5856d6 !important;
}

.el-button--primary.is-link:hover, .el-button--primary.is-text:hover {
  color: #4846c6 !important;
}

/* 統一標籤樣式 */
.el-tag {
  border-radius: 6px !important;
}
</style>
