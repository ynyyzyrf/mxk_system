<template>
  <div class="form-fill-container">
    <el-card>
      <template #header>
        <div class="card-header">
          <span>用戶表單填寫 (模擬)</span>
          <el-button type="primary" @click="handleSave">保存填寫值</el-button>
        </div>
      </template>

      <el-form :model="fillData" label-width="150px">
        <el-form-item 
          v-for="field in mockFields" 
          :key="field.field_id" 
          :label="field.field_name"
        >
          <el-input 
            v-model="fillData[field.field_id]" 
            :placeholder="field.field_desc"
            type="textarea"
            :rows="2"
          />
        </el-form-item>
      </el-form>
    </el-card>
  </div>
</template>

<script setup lang="ts">
import { ref } from 'vue'
import { ElMessage } from 'element-plus'

// 模擬已配置的字段列表 (全體掛靠在 1 市場定位)
const mockFields = ref([
  { 
    field_id: 1, 
    field_name: '①賽道', 
    field_desc: '填寫市場賽道詳情',
    attach_node_id: '1', // 掛靠在 1 市場定位
    offset_x: 20,
    offset_y: 60
  },
  { 
    field_id: 2, 
    field_name: '②A人群:地區+數字+群體', 
    field_desc: '填寫A人群詳情',
    attach_node_id: '1', // 強制掛靠在 1 市場定位
    offset_x: 20,
    offset_y: 120
  },
  { 
    field_id: 3, 
    field_name: '③B人群:地區+數字+群體(例:美國地區400萬餐企)', 
    field_desc: '填寫B人群詳情',
    attach_node_id: '1', // 強制掛靠在 1 市場定位
    offset_x: 20,
    offset_y: 180
  },
  { 
    field_id: 4, 
    field_name: '④定位', 
    field_desc: '填寫市場定位詳情',
    attach_node_id: '1', // 強制掛靠在 1 市場定位
    offset_x: 20,
    offset_y: 240
  }
])

// 用戶填寫的數據
const fillData = ref<Record<number, string>>({
  1: '',
  2: '',
  3: '',
  4: ''
})

const handleSave = () => {
  // 模擬保存到 localStorage 或 Vuex/Pinia
  localStorage.setItem('mock_fill_data', JSON.stringify(fillData.value))
  localStorage.setItem('mock_field_config', JSON.stringify(mockFields.value))
  ElMessage.success('保存成功！請前往畫布預覽查看渲染效果')
}
</script>

<style scoped>
.form-fill-container {
  padding: 20px;
  max-width: 800px;
  margin: 0 auto;
}
.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

/* 支持標籤換行 */
:deep(.el-form-item__label) {
  white-space: normal;
  word-break: break-all;
  line-height: 1.2;
  display: flex;
  align-items: center;
  justify-content: flex-end;
  height: auto;
  min-height: 32px;
}
</style>
