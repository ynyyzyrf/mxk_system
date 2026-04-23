<template>
  <div class="admin-task-group-detail">
    <el-card>
      <template #header>
        <div class="card-header" style="display: flex; justify-content: space-between; align-items: center;">
          <span>任務列表</span>
          <el-button @click="goBack">返回</el-button>
        </div>
      </template>

      <div style="display: flex; align-items: center; gap: 10px; margin-bottom: 10px;">
        <el-input
          v-model="userKeyword"
          clearable
          placeholder="搜索用戶"
          style="width: 320px"
          @keyup.enter="handleSearch"
          @clear="handleClear"
        >
          <template #append>
            <el-button type="primary" @click="handleSearch">搜索</el-button>
          </template>
        </el-input>
        <div style="width: 320px;">
          <el-date-picker
            v-model="completionRange"
            type="datetimerange"
            value-format="YYYY-MM-DD HH:mm:ss"
            format="YYYY-MM-DD HH:mm:ss"
            range-separator="~"
            start-placeholder="完成開始"
            end-placeholder="完成結束"
            clearable
            @change="handleSearch"
            style="width: 100%;"
          />
        </div>
      </div>
      <el-table :data="tasks" style="width: 100%">
        <el-table-column prop="task_name" label="任務名稱" />
        <el-table-column label="分配給">
          <template #default="{ row }">
            {{ row.target_user?.nickname || row.target_user?.username }}
          </template>
        </el-table-column>
        <el-table-column label="完成時間" width="180">
          <template #default="{ row }">
            {{ formatDateTime(row.update_time) }}
          </template>
        </el-table-column>
        <el-table-column label="發佈時間" width="180">
          <template #default="{ row }">
            {{ formatDateTime(row.create_time) }}
          </template>
        </el-table-column>
        <el-table-column label="截止時間" width="180">
          <template #default="{ row }">
            {{ formatDateTime(row.deadline) }}
          </template>
        </el-table-column>
        <el-table-column label="狀態" width="120">
          <template #default="{ row }">
            <el-tag :type="getStatusType(row.status)">{{ getStatusName(row.status) }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="查看" width="120">
          <template #default="{ row }">
            <el-button type="primary" link :disabled="row?.status !== 1" @click="openResultPreview(row)">查看</el-button>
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
import { ref, onMounted, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import axios from 'axios'
import { ElMessage } from 'element-plus'

const route = useRoute()
const router = useRouter()

const tasks = ref([])
const currentPage = ref(1)
const pageSize = ref(10)
const total = ref(0)
const userKeyword = ref('')
const completionRange = ref<any>([])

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

const getStatusName = (s: number) => ['待完成', '已完成', '逾期', '已取消'][s]
const getStatusType = (s: number) => ['info', 'success', 'warning', 'danger'][s]

const resultPreviewVisible = ref(false)
const resultPreviewUrl = ref('')

const getLatestResultImage = (row: any): string => {
  if (row.__resultLatest) return row.__resultLatest
  const raw = row?.form_data?.form_data
  if (!raw) {
    row.__resultLatest = ''
    return row.__resultLatest
  }
  try {
    const parsed = typeof raw === 'string' ? JSON.parse(raw) : raw
    const val = parsed?.__preview_image
    if (typeof val === 'string' && val) {
      row.__resultLatest = val
      return row.__resultLatest
    }
    row.__resultLatest = ''
    return row.__resultLatest
  } catch (e) {
    row.__resultLatest = ''
    return row.__resultLatest
  }
}

const openResultPreview = (row: any) => {
  const url = getLatestResultImage(row)
  if (!url) {
    ElMessage.warning('暫無預覽圖片，請讓用戶重新提交一次以生成預覽')
    return
  }
  resultPreviewUrl.value = url
  resultPreviewVisible.value = true
}

const fetchData = async () => {
  const taskKey = String(route.params.taskKey || '')
  if (!taskKey) return
  try {
    const headers = { Authorization: `Bearer ${localStorage.getItem('token')}` }
    const res = await axios.get('/api/admin/task/group_items', {
      headers,
      params: {
        task_key: taskKey,
        skip: (currentPage.value - 1) * pageSize.value,
        limit: pageSize.value,
        ...(userKeyword.value.trim() ? { user_keyword: userKeyword.value.trim() } : {}),
        ...(Array.isArray(completionRange.value) && completionRange.value.length === 2
          ? {
              completion_time_start: completionRange.value[0],
              completion_time_end: completionRange.value[1]
            }
          : {})
      }
    })
    tasks.value = res.data.items || []
    total.value = res.data.total || 0
  } catch (error) {
    console.error('Fetch error:', error)
    ElMessage.error('數據加載失敗')
  }
}

const handleSearch = () => {
  currentPage.value = 1
  fetchData()
}

const handleClear = () => {
  userKeyword.value = ''
  completionRange.value = []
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

const goBack = () => {
  router.push({ name: 'AdminTaskList' })
}

watch(() => route.params.taskKey, () => {
  currentPage.value = 1
  fetchData()
})

onMounted(fetchData)
</script>
