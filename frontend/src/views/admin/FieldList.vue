<template>
  <div class="field-list">
    <el-tabs v-model="activeTab" class="demo-tabs">
      <el-tab-pane label="字段列表" name="fields">
        <el-card class="box-card">
          <template #header>
            <div class="card-header">
              <span>字段列表</span>
            </div>
          </template>

          <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 10px;">
            <div style="display: flex; align-items: center; gap: 10px;">
              <el-input
                v-model="searchQuery"
                clearable
                placeholder="搜索字段名稱"
                style="width: 320px"
                @keyup.enter="handleSearch"
                @clear="handleSearch"
              >
                <template #append>
                  <el-button type="primary" @click="handleSearch">搜索</el-button>
                </template>
              </el-input>
            </div>
            <div style="display: flex; align-items: center; gap: 10px;">
              <el-select
                v-model="filterTemplateId"
                filterable
                clearable
                placeholder="搜索模板"
                style="width: 320px"
                @change="handleFilterChange"
                @clear="handleFilterChange"
              >
                <el-option
                  v-for="item in templateOptions"
                  :key="item.template_id"
                  :label="item.template_name"
                  :value="item.template_id"
                />
              </el-select>
              <el-button type="success" @click="handleImportClick">
                <el-icon><Upload /></el-icon> 導入字段
              </el-button>
              <input
                type="file"
                ref="fileInput"
                style="display: none"
                accept=".xlsx, .xls"
                @change="handleFileChange"
              />
              <el-button type="warning" @click="handleExportFields">
                <el-icon><Download /></el-icon> 導出字段
              </el-button>
              <el-button type="primary" @click="handleAdd">添加字段</el-button>
            </div>
          </div>
      
      <el-table :data="pagedFields" style="width: 100%">
        <el-table-column prop="field_name" label="字段名稱" />
        <el-table-column prop="field_type" label="字段類型">
          <template #default="{ row }">
            <el-tag>{{ getFieldTypeName(row.field_type) }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="field_desc" label="字段描述" />
        <el-table-column label="關聯模板" min-width="200">
          <template #default="{ row }">
            <div v-if="row.related_templates && row.related_templates.length > 0">
              <el-tag 
                v-for="(tpl, index) in row.related_templates" 
                :key="index" 
                size="small" 
                style="margin-right: 5px; margin-bottom: 5px;"
              >
                {{ tpl }}
              </el-tag>
            </div>
            <span v-else style="color: #909399; font-size: 12px;">無關聯</span>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="150">
          <template #default="{ row }">
            <el-button link type="primary" @click="handleEdit(row)">編輯</el-button>
            <el-button link type="danger" @click="handleDelete(row)" :disabled="row.is_default === 1">刪除</el-button>
          </template>
        </el-table-column>
      </el-table>

      <div class="pagination-container">
        <el-pagination
          v-model:current-page="currentPage"
          v-model:page-size="pageSize"
          :page-sizes="[10, 20, 50, 100]"
          layout="total, sizes, prev, pager, next, jumper"
          :total="filteredFields.length"
          @size-change="handleSizeChange"
          @current-change="handleCurrentChange"
        />
      </div>
    </el-card>
  </el-tab-pane>

  <el-tab-pane label="字段組管理" name="groups">
    <el-card class="box-card">
      <template #header>
        <div class="card-header">
          <span>字段組列表</span>
          <el-button type="primary" @click="handleAddGroup">新建字段組</el-button>
        </div>
      </template>
      
      <el-table :data="fieldGroups" style="width: 100%">
        <el-table-column prop="group_name" label="組名稱" width="200" />
        <el-table-column prop="group_desc" label="描述" />
        <el-table-column label="包含字段數" width="120">
          <template #default="{ row }">
            <el-tag type="info">{{ row.items?.length || 0 }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="150">
          <template #default="{ row }">
            <el-button link type="primary" @click="handleEditGroup(row)">編輯</el-button>
            <el-button link type="danger" @click="handleDeleteGroup(row)">刪除</el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-card>
  </el-tab-pane>
</el-tabs>

    <el-dialog v-model="dialogVisible" :title="isEdit ? '編輯字段' : '添加字段'" width="500px">
      <el-form :model="form" label-width="80px">
        <el-form-item label="字段名稱" required>
          <el-input v-model="form.field_name" placeholder="請輸入字段名稱" />
        </el-form-item>
        <el-form-item label="字段類型" required>
          <el-select v-model="form.field_type" placeholder="請選擇字段類型" style="width: 100%">
            <el-option label="單行文本" value="text" />
            <el-option label="多行文本" value="textarea" />
            <el-option label="數字輸入" value="number" />
            <el-option label="下拉單選" value="select" />
            <el-option label="下拉多選" value="multi_select" />
            <el-option label="時間選擇" value="date" />
            <el-option label="附件" value="file" />
            <el-option label="表格 (動態增行)" value="table" />
          </el-select>
        </el-form-item>
        <el-form-item label="字段描述">
          <el-input v-model="form.field_desc" type="textarea" placeholder="請輸入字段描述" />
        </el-form-item>
        
        <!-- 下拉選項配置 -->
        <el-form-item v-if="['select', 'multi_select'].includes(form.field_type)" label="選項配置">
          <div class="options-config-container">
            <div v-for="(opt, index) in optionList" :key="index" class="option-item">
              <el-input v-model="optionList[index]" placeholder="輸入選項內容" style="flex: 1" />
              <el-button link type="danger" @click="removeOption(index)" :disabled="optionList.length <= 1">
                <el-icon><Delete /></el-icon>
              </el-button>
            </div>
            <el-button type="primary" link @click="addOption" style="margin-top: 8px">
              <el-icon><Plus /></el-icon> 添加選項
            </el-button>
          </div>
        </el-form-item>

        <!-- 表格列配置 -->
        <el-form-item v-if="form.field_type === 'table'" label="表格列配置">
          <div class="options-config-container">
            <div v-for="(col, index) in tableColumns" :key="index" class="option-item">
              <el-input v-model="tableColumns[index].label" placeholder="列標題 (如: 問題1)" style="flex: 1" />
              <el-input v-model="tableColumns[index].placeholder" placeholder="提示文字" style="flex: 1" />
              <el-button link type="danger" @click="removeTableColumn(index)" :disabled="tableColumns.length <= 1">
                <el-icon><Delete /></el-icon>
              </el-button>
            </div>
            <el-button type="primary" link @click="addTableColumn" style="margin-top: 8px">
              <el-icon><Plus /></el-icon> 添加列
            </el-button>
          </div>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" @click="submitForm">確定</el-button>
      </template>
    </el-dialog>

    <!-- 字段組編輯彈窗 -->
    <el-dialog v-model="groupDialogVisible" :title="isGroupEdit ? '編輯字段組' : '新建字段組'" width="700px">
      <el-form :model="groupForm" label-width="80px">
        <el-form-item label="組名稱" required>
          <el-input v-model="groupForm.group_name" placeholder="請輸入組名稱" />
        </el-form-item>
        <el-form-item label="描述">
          <el-input v-model="groupForm.group_desc" type="textarea" placeholder="請輸入描述" />
        </el-form-item>
        <el-form-item label="包含字段">
          <FieldTransfer 
            v-model="groupForm.field_ids" 
            :all-fields="fields" 
          />
        </el-form-item>
      </el-form>
      <template #footer>
        <span class="dialog-footer">
          <el-button @click="groupDialogVisible = false">取消</el-button>
          <el-button type="primary" @click="handleGroupSubmit">確定</el-button>
        </span>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, computed, watch } from 'vue'
import axios from 'axios'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Delete, Plus, Upload, Download } from '@element-plus/icons-vue'
import * as XLSX from 'xlsx'

import FieldTransfer from '@/components/FieldTransfer.vue'

const fields = ref([])
const searchQuery = ref('') // 搜索關鍵字
const fieldGroups = ref([]) // 字段組列表
const activeTab = ref('fields') // 當前激活的 Tab
const groupDialogVisible = ref(false)
const isGroupEdit = ref(false)
const groupForm = ref({
  group_id: undefined,
  group_name: '',
  group_desc: '',
  field_ids: []
})
const templateOptions = ref([]) // 模板篩選選項
const filterTemplateId = ref('') // 當前選中的模板ID
const dialogVisible = ref(false)
const isEdit = ref(false)
const optionList = ref(['']) // 用於管理選項列表
const tableColumns = ref([{ label: '', placeholder: '' }]) // 用於管理表格列配置
const fileInput = ref<HTMLInputElement | null>(null)

const form = ref({
  field_name: '',
  field_type: 'text',
  field_desc: '',
  field_options: '',
  // 保持這些字段存在以避免提交時出錯，但前端不再顯示配置入口
  attach_node_id: '',
  offset_x: 0,
  offset_y: 0
})

// 畫布節點選項 (雖然前端不顯示了，但保留代碼以備後續可能的恢復或兼容)
const nodeOptions = [
  { label: '1 市場定位 (node1)', value: '1' },
  { label: '2 品牌對內表達 (node2)', value: '2' },
  { label: '3 內部成員 (node3)', value: '3' },
  { label: '4 解決方案 (node4)', value: '4' },
  { label: '5 產品優化 (node5)', value: '5' },
  { label: '6 服務提升 (node6)', value: '6' },
  { label: '7 消費者用戶心智/傳播 (node7)', value: '7' },
  { label: '8 裂變傳播 (node8)', value: '8' },
  { label: '9 拉新客戶/用戶 (node9)', value: '9' }
]

// 分頁相關
const currentPage = ref(1)
const pageSize = ref(10)

// 過濾後的字段列表
const filteredFields = computed(() => {
  let result = fields.value
  if (searchQuery.value) {
    const q = searchQuery.value.toLowerCase()
    result = result.filter((f: any) => f.field_name.toLowerCase().includes(q))
  }
  return result
})

const pagedFields = computed(() => {
  const start = (currentPage.value - 1) * pageSize.value
  const end = start + pageSize.value
  return filteredFields.value.slice(start, end)
})

const handleSizeChange = (val: number) => {
  pageSize.value = val
  currentPage.value = 1
}

const handleCurrentChange = (val: number) => {
  currentPage.value = val
}

const handleSearch = () => {
  currentPage.value = 1
}

watch(searchQuery, () => {
  currentPage.value = 1
})

const getFieldTypeName = (type: string) => {
  const map: any = {
    text: '單行文本',
    textarea: '多行文本',
    number: '數字輸入',
    select: '下拉單選',
    multi_select: '下拉多選',
    date: '時間選擇',
    file: '附件',
    table: '表格 (動態增行)'
  }
  return map[type] || type
}

const fetchFieldGroups = async () => {
  try {
    const res = await axios.get('/api/admin/field-group/list', {
      headers: { Authorization: `Bearer ${localStorage.getItem('token')}` }
    })
    fieldGroups.value = res.data
  } catch (error) {
    console.error('獲取字段組失敗', error)
  }
}

const fetchTemplates = async () => {
  try {
    const res = await axios.get('/api/admin/template/options', {
      headers: { Authorization: `Bearer ${localStorage.getItem('token')}` }
    })
    templateOptions.value = res.data
  } catch (e) {
    console.error('獲取模板列表失敗', e)
  }
}

const fetchFields = async () => {
  const params: any = {}
  if (filterTemplateId.value) {
    params.template_id = filterTemplateId.value
  }
  
  const res = await axios.get('/api/admin/field/list', {
    headers: { Authorization: `Bearer ${localStorage.getItem('token')}` },
    params
  })
  // 將字段按 ID 倒序排列，確保最新創建的顯示在最前面
  fields.value = res.data.sort((a: any, b: any) => b.field_id - a.field_id)
}

const handleFilterChange = () => {
  currentPage.value = 1 // 重置頁碼
  fetchFields()
}

const handleImportClick = () => {
  fileInput.value?.click()
}

const handleFileChange = async (event: Event) => {
  const target = event.target as HTMLInputElement
  if (!target.files || target.files.length === 0) return

  const file = target.files[0]
  const formData = new FormData()
  formData.append('file', file)

  try {
    const res = await axios.post('/api/admin/field/import', formData, {
      headers: {
        'Content-Type': 'multipart/form-data',
        Authorization: `Bearer ${localStorage.getItem('token')}`
      }
    })
    ElMessage.success(res.data.message)
    fetchFields()
  } catch (error: any) {
    console.error('導入失敗', error)
    ElMessage.error(error.response?.data?.detail || '導入失敗')
  } finally {
    // 清空 input，允許重複上傳同一文件
    target.value = ''
  }
}

const handleTypeChange = (val: string) => {
  // 如果切換到下拉類型，且當前沒有選項，則初始化一個空選項
  if (['select', 'multi_select'].includes(val) && optionList.value.length === 0) {
    optionList.value = ['']
  }
  // 如果切換到表格類型，初始化列配置
  if (val === 'table' && tableColumns.value.length === 0) {
    tableColumns.value = [{ label: '', placeholder: '' }]
  }
}

const handleAdd = () => {
  isEdit.value = false
  optionList.value = [''] // 初始化為一個空選項
  tableColumns.value = [{ label: '', placeholder: '' }] // 初始化為一個空列
  form.value = {
    field_name: '',
    field_type: 'text',
    field_desc: '',
    field_options: '',
    attach_node_id: '',
    offset_x: 0,
    offset_y: 0
  }
  dialogVisible.value = true
}

const handleEdit = (row: any) => {
  isEdit.value = true
  // 解析已有的選項
  if (['select', 'multi_select'].includes(row.field_type)) {
    try {
      const parsed = JSON.parse(row.field_options || '[]')
      optionList.value = Array.isArray(parsed) && parsed.length > 0 ? parsed : ['']
    } catch (e) {
      optionList.value = ['']
    }
  } else {
    optionList.value = ['']
  }

  // 解析表格列配置
  if (row.field_type === 'table') {
    try {
      const parsed = JSON.parse(row.field_options || '[]')
      tableColumns.value = Array.isArray(parsed) && parsed.length > 0 ? parsed : [{ label: '', placeholder: '' }]
    } catch (e) {
      tableColumns.value = [{ label: '', placeholder: '' }]
    }
  } else {
    tableColumns.value = [{ label: '', placeholder: '' }]
  }

  form.value = {
    ...row,
    attach_node_id: row.attach_node_id || '',
    offset_x: row.offset_x || 0,
    offset_y: row.offset_y || 0
  }
  dialogVisible.value = true
}

const addOption = () => {
  optionList.value.push('')
}

const removeOption = (index: number) => {
  optionList.value.splice(index, 1)
}

const addTableColumn = () => {
  tableColumns.value.push({ label: '', placeholder: '' })
}

const removeTableColumn = (index: number) => {
  tableColumns.value.splice(index, 1)
}

const handleDelete = (row: any) => {
  ElMessageBox.confirm('確定要刪除該字段嗎？', '提示', { type: 'warning' }).then(async () => {
    await axios.delete(`/api/admin/field/delete/${row.field_id}`, {
      headers: { Authorization: `Bearer ${localStorage.getItem('token')}` }
    })
    ElMessage.success('刪除成功')
    fetchFields()
  })
}

const submitForm = async () => {
  try {
    // 如果是下拉類型，將 optionList 轉換為 JSON 字符串
    if (['select', 'multi_select'].includes(form.value.field_type)) {
      const filteredOptions = optionList.value.filter(opt => opt.trim() !== '')
      if (filteredOptions.length === 0) {
        ElMessage.warning('請至少添加一個有效選項')
        return
      }
      form.value.field_options = JSON.stringify(filteredOptions)
    }

    // 如果是表格類型，將 tableColumns 轉換為 JSON 字符串
    if (form.value.field_type === 'table') {
      const filteredCols = tableColumns.value.filter(col => col.label.trim() !== '')
      if (filteredCols.length === 0) {
        ElMessage.warning('請至少添加一個有效表格列')
        return
      }
      form.value.field_options = JSON.stringify(filteredCols)
    }

    const url = isEdit.value ? `/api/admin/field/edit/${(form.value as any).field_id}` : '/api/admin/field/add'
    const method = isEdit.value ? 'put' : 'post'
    await (axios as any)[method](url, form.value, {
      headers: { Authorization: `Bearer ${localStorage.getItem('token')}` }
    })
    ElMessage.success(isEdit.value ? '修改成功' : '添加成功')
    dialogVisible.value = false
    fetchFields()
  } catch (error) {
    ElMessage.error('操作失敗')
  }
}

const handleAddGroup = () => {
  isGroupEdit.value = false
  groupForm.value = {
    group_id: undefined,
    group_name: '',
    group_desc: '',
    field_ids: []
  }
  groupDialogVisible.value = true
}

const handleEditGroup = (row: any) => {
  isGroupEdit.value = true
  groupForm.value = {
    group_id: row.group_id,
    group_name: row.group_name,
    group_desc: row.group_desc,
    field_ids: row.items.map((f: any) => f.field_id)
  }
  groupDialogVisible.value = true
}

const handleDeleteGroup = (row: any) => {
  ElMessageBox.confirm('確定要刪除該字段組嗎？', '提示', { type: 'warning' }).then(async () => {
    await axios.delete(`/api/admin/field-group/delete/${row.group_id}`, {
      headers: { Authorization: `Bearer ${localStorage.getItem('token')}` }
    })
    ElMessage.success('刪除成功')
    fetchFieldGroups()
  })
}

const handleGroupSubmit = async () => {
  try {
    if (!groupForm.value.group_name) {
      ElMessage.warning('請輸入組名稱')
      return
    }
    
    const url = isGroupEdit.value ? `/api/admin/field-group/edit/${groupForm.value.group_id}` : '/api/admin/field-group/add'
    const method = isGroupEdit.value ? 'put' : 'post'
    
    await (axios as any)[method](url, groupForm.value, {
      headers: { Authorization: `Bearer ${localStorage.getItem('token')}` }
    })
    
    ElMessage.success(isGroupEdit.value ? '修改成功' : '創建成功')
    groupDialogVisible.value = false
    fetchFieldGroups()
  } catch (error) {
    ElMessage.error('操作失敗')
  }
}
// 導出字段功能
const handleExportFields = () => {
  try {
    // 獲取經過篩選的所有字段（包含搜索和模板篩選）
    const fieldsToExport = filteredFields.value.map((field: any) => ({
      '字段名稱': field.field_name
    }))

    if (fieldsToExport.length === 0) {
      ElMessage.warning('當前沒有可導出的字段')
      return
    }

    // 創建工作表
    const worksheet = XLSX.utils.json_to_sheet(fieldsToExport)
    
    // 創建工作簿
    const workbook = XLSX.utils.book_new()
    XLSX.utils.book_append_sheet(workbook, worksheet, '字段列表')
    
    // 生成文件名（帶時間戳和模板名稱）
    const timestamp = new Date().toISOString().replace(/[:.]/g, '-').slice(0, -5)
    let filename = '字段列表'
    
    // 如果有篩選模板，在文件名中包含模板名稱
    if (filterTemplateId.value) {
      const selectedTemplate = templateOptions.value.find((t: any) => t.template_id === filterTemplateId.value)
      if (selectedTemplate) {
        filename = `${selectedTemplate.template_name}_字段列表`
      }
    }
    
    filename = `${filename}_${timestamp}.xlsx`
    
    // 導出文件
    XLSX.writeFile(workbook, filename)
    
    ElMessage.success(`成功導出 ${fieldsToExport.length} 個字段`)
  } catch (error) {
    console.error('導出失敗', error)
    ElMessage.error('導出失敗，請重試')
  }
}


onMounted(() => {
  fetchFields()
  fetchTemplates()
  fetchFieldGroups()
})
</script>

<style scoped>
.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.header-right {
  display: flex;
  align-items: center;
}

.pagination-container {
  margin-top: 20px;
  display: flex;
  justify-content: flex-end;
}

.options-config-container {
  display: flex;
  flex-direction: column;
  gap: 8px;
  width: 100%;
}

.option-item {
  display: flex;
  gap: 10px;
  align-items: center;
}
</style>
