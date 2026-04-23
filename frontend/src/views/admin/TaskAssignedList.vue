<template>
  <div class="admin-task-list">
    <el-card>
      <template #header>
        <div class="card-header">
          <span>任務列表</span>
        </div>
      </template>

      <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 10px;">
        <div style="display: flex; align-items: center; gap: 10px;">
          <el-input
            v-model="taskNameKeyword"
            clearable
            placeholder="搜索任務名稱"
            style="width: 320px"
            @keyup.enter="handleSearch"
            @clear="handleClear"
          >
            <template #append>
              <el-button type="primary" @click="handleSearch">搜索</el-button>
            </template>
          </el-input>
        </div>
        <div style="display: flex; align-items: center; gap: 10px;">
          <el-select
            v-model="selectedTemplateId"
            filterable
            clearable
            placeholder="搜索模板"
            style="width: 320px"
            @change="handleTemplateChange"
            @clear="handleTemplateClear"
          >
            <el-option
              v-for="tpl in templates"
              :key="tpl.template_id"
              :label="tpl.template_name"
              :value="tpl.template_id"
            />
          </el-select>
          <el-button type="primary" @click="handleExport">導出為Excel</el-button>
        </div>
      </div>
      <el-table :data="allTasks" style="width: 100%">
        <el-table-column prop="task_id" label="任務ID" width="120" />
        <el-table-column prop="task_name" label="任務名稱" />
        <el-table-column label="發佈時間" width="180">
          <template #default="{ row }">
            {{ formatDateTime(row.publish_time) }}
          </template>
        </el-table-column>
        <el-table-column label="優先級">
          <template #default="{ row }">
            <el-tag :type="getPriorityType(row.priority)">{{ getPriorityName(row.priority) }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="查看" width="120">
          <template #default="{ row }">
            <el-button type="primary" link @click="openDetail(row)">查看</el-button>
          </template>
        </el-table-column>
      </el-table>

      <div style="margin-top: 20px; display: flex; justify-content: flex-end;">
        <el-pagination
          v-model:current-page="currentPage"
          v-model:page-size="pageSize"
          :page-sizes="[10, 20, 50, 100]"
          :background="true"
          layout="total, sizes, prev, pager, next, jumper"
          :total="total"
          @size-change="handleSizeChange"
          @current-change="handleCurrentChange"
        />
      </div>
    </el-card>
    <el-image-viewer
      v-if="resultPreviewVisible && resultPreviewUrl"
      :url-list="[resultPreviewUrl]"
      :initial-index="0"
      :z-index="3000"
      @close="resultPreviewVisible = false"
    />
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import axios from 'axios'
import { ElLoading, ElMessage } from 'element-plus'

const taskNameKeyword = ref('')
const templates = ref<any[]>([])
const selectedTemplateId = ref<number | null>(null)
const allTasks = ref([])
const currentPage = ref(1)
const pageSize = ref(10)
const total = ref(0)
const router = useRouter()

const formatDateTime = (value: any) => {
  if (!value) return ''
  if (value instanceof Date) {
    const y = value.getFullYear()
    const m = String(value.getMonth() + 1).padStart(2, '0')
    const d = String(value.getDate()).padStart(2, '0')
    const hh = String(value.getHours()).padStart(2, '0')
    const mm = String(value.getMinutes()).padStart(2, '0')
    const ss = String(value.getSeconds()).padStart(2, '0')
    return `${y}-${m}-${d} ${hh}:${mm}:${ss}`
  }
  if (typeof value === 'string') {
    let s = value.replace('T', ' ').replace('Z', '')
    s = s.replace(/\.\d+/, '')
    s = s.replace(/([+-]\d{2}:?\d{2})$/, '')
    return s.trim()
  }
  return String(value)
}

const getPriorityName = (p: number) => ['低', '中', '高'][p]
const getPriorityType = (p: number) => ['info', 'warning', 'danger'][p]

const openDetail = (row: any) => {
  const key = row?.task_key
  if (!key) {
    ElMessage.error('缺少任務分組標識')
    return
  }
  router.push({ name: 'AdminTaskGroupDetail', params: { taskKey: key } })
}

const handleExport = async () => {
  try {
    const loading = ElLoading.service({
      lock: true,
      text: '正在導出...',
      background: 'rgba(0, 0, 0, 0.7)',
    })
    const response = await axios.get('/api/admin/task/export', {
      headers: { Authorization: `Bearer ${localStorage.getItem('token')}` },
      params: {
        ...(taskNameKeyword.value.trim() ? { task_name_keyword: taskNameKeyword.value.trim() } : {}),
        ...(selectedTemplateId.value != null ? { template_id: selectedTemplateId.value } : {})
      },
      responseType: 'blob'
    })
    loading.close()

    const url = window.URL.createObjectURL(new Blob([response.data]))
    const link = document.createElement('a')
    link.href = url
    link.setAttribute('download', `任務列表_${new Date().getTime()}.xlsx`)
    document.body.appendChild(link)
    link.click()
    document.body.removeChild(link)
    ElMessage.success('導出成功')
  } catch (error) {
    console.error('Export error:', error)
    ElMessage.error('導出失敗')
  }
}

const fetchTemplates = async () => {
  try {
    const headers = { Authorization: `Bearer ${localStorage.getItem('token')}` }
    const res = await axios.get('/api/admin/template/options', { headers })
    templates.value = res.data || []
  } catch (error: any) {
    console.error('Fetch templates error:', error)
    ElMessage.error('模板加載失敗')
  }
}

const fetchData = async () => {
  try {
    const headers = { Authorization: `Bearer ${localStorage.getItem('token')}` }
    const taskRes = await axios.get('/api/admin/task/group_list', {
      headers,
      params: {
        skip: (currentPage.value - 1) * pageSize.value,
        limit: pageSize.value,
        ...(taskNameKeyword.value.trim() ? { task_name_keyword: taskNameKeyword.value.trim() } : {}),
        ...(selectedTemplateId.value != null ? { template_id: selectedTemplateId.value } : {})
      }
    })

    allTasks.value = taskRes.data.items || []
    total.value = taskRes.data.total || 0
  } catch (error: any) {
    console.error('Fetch error:', error)
    ElMessage.error('數據加載失敗')
  }
}

const handleSearch = () => {
  currentPage.value = 1
  fetchData()
}

const handleClear = () => {
  taskNameKeyword.value = ''
  currentPage.value = 1
  fetchData()
}

const handleTemplateChange = () => {
  currentPage.value = 1
  fetchData()
}

const handleTemplateClear = () => {
  selectedTemplateId.value = null
  currentPage.value = 1
  fetchData()
}

const handleSizeChange = (val: number) => {
  pageSize.value = val
  currentPage.value = 1
  fetchData()
}

const handleCurrentChange = (val: number) => {
  currentPage.value = val
  fetchData()
}

onMounted(() => {
  fetchTemplates()
  fetchData()
})
</script>
