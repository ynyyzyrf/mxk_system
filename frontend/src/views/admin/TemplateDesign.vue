<template>
  <div class="template-design-container">
    <div class="design-header">
      <div class="header-left">
        <el-button @click="$router.back()" link>
          <el-icon><ArrowLeft /></el-icon> 返回列表
        </el-button>
        <span class="template-name">{{ templateName }} - 通用模型表單設計</span>
      </div>
      <div class="header-right">
        <el-button type="primary" @click="handleSave" :loading="saving">保存表單配置</el-button>
      </div>
    </div>
    
    <div class="design-body">
      <!-- 使用標準 FormMaking 名稱 -->
      <fm-making-form 
        v-if="templateName"
        ref="makingFormRef" 
        style="height: 100%;"
        preview 
        generate-code 
        generate-json
      >
      </fm-making-form>
      <div v-else class="loading-box">
        <el-skeleton :rows="10" animated />
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import { ArrowLeft } from '@element-plus/icons-vue'
import axios from 'axios'
import { ElMessage } from 'element-plus'

const route = useRoute()
const templateId = route.params.id
const templateName = ref('')
const saving = ref(false)
const makingFormRef = ref(null)

const fetchTemplate = async () => {
  try {
    const res = await axios.get(`/api/admin/template/list`, {
      headers: { Authorization: `Bearer ${localStorage.getItem('token')}` }
    })
    const template = res.data.find((t: any) => t.template_id === Number(templateId))
    
    if (template) {
      templateName.value = template.template_name
      
      if (template.model_config_json) {
        // 給組件一點渲染時間後加載數據
        setTimeout(() => {
          if (makingFormRef.value) {
            try {
              const config = JSON.parse(template.model_config_json)
              if (makingFormRef.value.setJSON) {
                makingFormRef.value.setJSON(config)
              } else if (makingFormRef.value.setJson) {
                makingFormRef.value.setJson(config)
              }
            } catch (e) {
              console.error('解析表單配置失敗:', e)
            }
          }
        }, 300)
      }
    }
  } catch (error) {
    console.error('獲取模板失敗:', error)
  }
}

const handleSave = async () => {
  if (!makingFormRef.value) return
  
  saving.value = true
  try {
    let jsonConfig = {}
    if (makingFormRef.value.getJSON) {
      jsonConfig = makingFormRef.value.getJSON()
    } else if (makingFormRef.value.getJson) {
      jsonConfig = makingFormRef.value.getJson()
    }
    
    const configString = JSON.stringify(jsonConfig)
    
    await axios.put(`/api/admin/template/edit/${templateId}`, {
      model_config_json: configString
    }, {
      headers: { 
        Authorization: `Bearer ${localStorage.getItem('token')}`,
        'Content-Type': 'application/json'
      }
    })
    
    ElMessage.success('表單配置已成功保存')
  } catch (error: any) {
    console.error('保存設計失敗:', error)
    ElMessage.error('保存失敗')
  } finally {
    saving.value = false
  }
}

onMounted(() => {
  fetchTemplate()
})
</script>

<style scoped>
.template-design-container {
  height: calc(100vh - 60px);
  display: flex;
  flex-direction: column;
  background: #fff;
}

.design-header {
  height: 60px;
  background: #fff;
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 0 25px;
  border-bottom: 1px solid #e0e0e0;
}

.header-left {
  display: flex;
  align-items: center;
  gap: 20px;
}

.template-name {
  font-weight: 600;
  font-size: 18px;
}

.design-body {
  flex: 1;
  overflow: hidden;
  padding: 0;
}

.loading-box {
  padding: 20px;
}

:deep(.fm-making-form) {
  height: 100% !important;
}
</style>
