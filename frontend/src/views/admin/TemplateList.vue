<template>
  <div class="template-list">
    <el-card>
      <template #header>
        <div class="card-header">
          <span>模板管理</span>
          <el-button type="primary" @click="handleAdd">添加模板</el-button>
        </div>
      </template>
      
      <el-table :data="pagedTemplates" style="width: 100%">
        <el-table-column prop="template_name" label="模板名稱" />
        <el-table-column prop="template_desc" label="描述" />
        <el-table-column prop="tag" label="標籤" width="100">
          <template #default="{ row }">
            <el-tag v-if="row.tag" type="info" size="small">{{ row.tag }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="model_type" label="模型類型">
          <template #default="{ row }">
            <span v-if="row.model_type === 1">通用模型</span>
            <span v-else-if="row.model_type === 2">畫布模型</span>
          </template>
        </el-table-column>
        <el-table-column prop="use_count" label="使用次數" width="100" />
        <el-table-column label="狀態" width="100">
          <template #default="{ row }">
            <el-tag :type="row.status === 1 ? 'success' : 'info'">
              {{ row.status === 1 ? '已發布' : '草稿' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="200">
          <template #default="{ row }">
            <el-button link type="primary" @click="handleView(row)">查看</el-button>
            <el-button link type="primary" @click="handleEdit(row)">編輯</el-button>
            <el-button link type="danger" @click="handleDelete(row)">刪除</el-button>
          </template>
        </el-table-column>
      </el-table>
      <div class="pagination-container">
        <el-pagination
          v-model:current-page="currentPage"
          v-model:page-size="pageSize"
          :page-sizes="[10, 20, 50, 100]"
          layout="total, sizes, prev, pager, next, jumper"
          :total="templates.length"
          @size-change="handleSizeChange"
          @current-change="handleCurrentChange"
        />
      </div>
    </el-card>

    <el-dialog v-model="dialogVisible" title="模板編輯" width="90%" top="5vh" style="max-width: 1200px;">
      <el-form :model="form" label-width="100px" style="max-height: 80vh; overflow-y: auto;">
        <el-form-item label="模板名稱" required>
          <el-input v-model="form.template_name" />
        </el-form-item>
        <el-form-item label="描述">
          <el-input v-model="form.template_desc" type="textarea" />
        </el-form-item>
        <el-form-item label="標籤">
          <el-select v-model="form.tag" placeholder="請選擇標籤" clearable style="width: 100%">
            <el-option label="道" value="道" />
            <el-option label="法" value="法" />
            <el-option label="術" value="術" />
            <el-option label="器" value="器" />
            <el-option label="勢" value="勢" />
          </el-select>
        </el-form-item>
        <el-form-item label="模型類型">
        <el-radio-group v-model="form.model_type">
          <el-radio :label="1">通用模型</el-radio>
          <el-radio :label="2">畫布模型</el-radio>
        </el-radio-group>
      </el-form-item>
      <el-form-item label="關聯字段" prop="fields" v-if="form.model_type === 2">
        <div class="canvas-model-editor">
          <el-steps :active="activeStep" finish-status="success" simple class="canvas-steps">
            <el-step title="選擇字段" />
            <el-step title="佈局配置" />
          </el-steps>

          <div v-show="activeStep === 0" class="canvas-step-panel">
            <FieldTransfer 
              v-model="selectedFields" 
              :all-fields="allFields" 
            />
            <div style="margin-top: 10px; text-align: right;">
              <el-button type="primary" @click="activeStep = 1">下一步：配置佈局</el-button>
            </div>
          </div>

          <div v-show="activeStep === 1" class="canvas-step-panel">
            <TemplateLayoutEditor
              v-if="activeStep === 1" 
              :selected-fields="selectedFieldsObjects"
              :initial-sections="currentSections"
              :initial-fields-config="currentFieldsConfig"
              @update:layout="handleLayoutUpdate"
            />
            <div style="margin-top: 10px; text-align: right;">
              <el-button @click="activeStep = 0">上一步</el-button>
            </div>
          </div>
        </div>
      </el-form-item>
        <el-form-item label="狀態">
          <el-switch v-model="form.status" :active-value="1" :inactive-value="0" active-text="發布" inactive-text="草稿" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" @click="submitForm">確定</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, computed, watch } from 'vue'
import { useRouter } from 'vue-router'
import axios from 'axios'
import { ElMessage, ElMessageBox } from 'element-plus'
import FieldTransfer from '@/components/FieldTransfer.vue'
import TemplateLayoutEditor from '@/components/TemplateLayoutEditor.vue'

const router = useRouter()
const templates = ref([])
const allFields = ref([])
const selectedFields = ref([]) // 存儲 ID 數組
const dialogVisible = ref(false)
const isEdit = ref(false)
const activeStep = ref(0) // 編輯步驟：0=選字段，1=配置佈局

// 佈局數據
const currentSections = ref([])
const currentFieldsConfig = ref([])
const finalLayoutData = ref({ sections: [], fields: [] })

const form = ref({
  template_name: '',
  template_desc: '',
  model_type: 1,
  status: 0,
  fields: []
})

// 計算屬性：將 selectedFields ID 數組轉換為對象數組，供 LayoutEditor 使用
const selectedFieldsObjects = computed(() => {
  if (!allFields.value.length) return []
  return selectedFields.value.map(id => allFields.value.find((f: any) => f.field_id === id)).filter(Boolean)
})

// 接收 LayoutEditor 的更新
const handleLayoutUpdate = (data: any) => {
  finalLayoutData.value = data
}

// 分頁相關
const currentPage = ref(1)
const pageSize = ref(10)

const pagedTemplates = computed(() => {
  const start = (currentPage.value - 1) * pageSize.value
  const end = start + pageSize.value
  return templates.value.slice(start, end)
})

const handleSizeChange = (val: number) => {
  pageSize.value = val
  currentPage.value = 1
}

const handleCurrentChange = (val: number) => {
  currentPage.value = val
}

const fetchTemplates = async () => {
  const res = await axios.get('/api/admin/template/list', {
    headers: { Authorization: `Bearer ${localStorage.getItem('token')}` }
  })
  templates.value = res.data
}

const fetchFields = async () => {
  const res = await axios.get('/api/admin/field/list', {
    headers: { Authorization: `Bearer ${localStorage.getItem('token')}` }
  })
  allFields.value = res.data
}

const handleAdd = () => {
  isEdit.value = false
  activeStep.value = 0
  form.value = { template_name: '', template_desc: '', model_type: 1, status: 0, fields: [] }
  selectedFields.value = []
  currentSections.value = []
  currentFieldsConfig.value = []
  finalLayoutData.value = { sections: [], fields: [] }
  dialogVisible.value = true
}

const handleView = async (row: any) => {
  try {
    if (row.model_type === 1) {
      // 通用模型跳轉到表單設計界面
      await router.push({ 
        name: 'AdminTemplateDesign', 
        params: { id: row.template_id } 
      })
    } else if (row.model_type === 2) {
      // 畫布模型跳轉到 Canvas 編輯器
      await router.push({
        name: 'AdminTemplateCanvas',
        params: { id: row.template_id }
      })
    }
  } catch (err: any) {
    console.error('Navigation error details:', err)
    // 如果是重複導航錯誤，可以忽略
    if (err && err.name !== 'NavigationDuplicated') {
      ElMessage.error(`跳轉失敗: ${err.message || '請檢查路由配置'}`)
    }
  }
}

const handleEdit = (row: any) => {
  isEdit.value = true
  activeStep.value = 0
  form.value = { ...row }
  selectedFields.value = row.fields.map((f: any) => f.field_id)
  
  // 準備佈局編輯器的初始數據
  currentSections.value = row.sections || []
  currentFieldsConfig.value = row.fields.map((f: any) => ({
    field_id: f.field_id,
    sort: f.sort,
    is_required: f.is_required,
    section_id: f.section_id
  }))
  finalLayoutData.value = { sections: [], fields: [] }
  
  dialogVisible.value = true
}

const handleDelete = (row: any) => {
  ElMessageBox.confirm('確定要刪除該模板嗎？', '提示', { type: 'warning' }).then(async () => {
    try {
      await axios.delete(`/api/admin/template/delete/${row.template_id}`, {
        headers: { Authorization: `Bearer ${localStorage.getItem('token')}` }
      })
      ElMessage.success('刪除成功')
      fetchTemplates()
    } catch (error: any) {
      const msg = error.response?.data?.detail || error.message || '刪除失敗'
      ElMessage.error(msg)
    }
  })
}

const submitForm = async () => {
  try {
    // 構建提交數據
    // 注意：我們優先使用 finalLayoutData 中的配置（來自 LayoutEditor）
    // 但如果用戶在第一步修改了 selectedFields 卻沒有進入第二步，
    // finalLayoutData 可能不是最新的（雖然 watch 會觸發，但初始化可能需要注意）
    
    // 安全起見，如果是在畫布模型下，我們使用 finalLayoutData
    let fieldsToSubmit = []
    let sectionsToSubmit = []
    
    if (form.value.model_type === 2) {
      const hasLayoutData = finalLayoutData.value.fields.length > 0 || finalLayoutData.value.sections.length > 0
      if (hasLayoutData) {
        fieldsToSubmit = finalLayoutData.value.fields.length > 0
          ? finalLayoutData.value.fields
          : selectedFields.value.map((id, index) => ({
              field_id: id,
              sort: index,
              is_required: 1
            }))
        sectionsToSubmit = finalLayoutData.value.sections
      } else {
        // 如果用戶沒進入第二步，使用默認配置（全部未分組或默認分組）
        fieldsToSubmit = selectedFields.value.map((id, index) => ({
          field_id: id,
          sort: index,
          is_required: 1
        }))
      }
    } else {
      // 通用模型暫時不使用分組
      fieldsToSubmit = [] // 通用模型可能不需要在這裡保存字段，或者邏輯不同
    }

    const data = {
      ...form.value,
      fields: fieldsToSubmit,
      sections: sectionsToSubmit
    }
    
    const url = isEdit.value ? `/api/admin/template/edit/${(form.value as any).template_id}` : '/api/admin/template/add'
    const method = isEdit.value ? 'put' : 'post'
    await (axios as any)[method](url, data, {
      headers: { Authorization: `Bearer ${localStorage.getItem('token')}` }
    })
    ElMessage.success('操作成功')
    dialogVisible.value = false
    fetchTemplates()
  } catch (error: any) {
    console.error('操作失敗:', error)
    const msg = error.response?.data?.detail || error.message || '操作失敗'
    ElMessage.error(msg)
  }
}

onMounted(() => {
  fetchTemplates()
  fetchFields()
})
</script>

<style scoped>
.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.pagination-container {
  margin-top: 20px;
  display: flex;
  justify-content: flex-end;
}

.canvas-model-editor {
  width: 100%;
  display: flex;
  flex-direction: column;
}

.canvas-steps {
  margin-bottom: 12px;
}

.canvas-step-panel {
  width: 100%;
  min-height: 400px;
}
</style>
