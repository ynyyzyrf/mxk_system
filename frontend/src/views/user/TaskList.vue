<template>
  <div class="user-tasks">
    <el-card>
      <template #header>
        <div class="card-header">
          <span>我的任務</span>
        </div>
      </template>
      
      <el-table :data="pagedTasks" style="width: 100%">
        <el-table-column prop="task_name" label="任務名稱" />
        <el-table-column label="模板">
          <template #default="{ row }">
            {{ row.template?.template_name }}
          </template>
        </el-table-column>
        <el-table-column label="截止日期">
          <template #default="{ row }">
            {{ formatDateTime(row.deadline) }}
          </template>
        </el-table-column>
        <el-table-column label="優先級">
          <template #default="{ row }">
            <el-tag :type="getPriorityType(row.priority)">{{ getPriorityName(row.priority) }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="狀態">
          <template #default="{ row }">
            <el-tag :type="getStatusType(row.status)">{{ getStatusName(row.status) }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="120">
          <template #default="{ row }">
            <el-button 
              type="primary" 
              link 
              @click="$router.push(`/app/task/${row.task_id}`)"
            >
              {{ row.status === 1 ? '修改填寫' : '去填寫' }}
            </el-button>
          </template>
        </el-table-column>
      </el-table>

      <div class="pagination-container">
        <el-pagination
          v-model:current-page="currentPage"
          v-model:page-size="pageSize"
          :page-sizes="[10, 20, 50, 100]"
          layout="total, sizes, prev, pager, next, jumper"
          :total="total"
          @size-change="handleSizeChange"
          @current-change="handleCurrentChange"
        />
      </div>
    </el-card>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, computed, watch } from 'vue'
import axios from 'axios'

const tasks = ref([])
const total = ref(0)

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

// 分頁相關
const currentPage = ref(1)
const pageSize = ref(10)

const pagedTasks = computed(() => {
  return tasks.value
})

const handleSizeChange = (val: number) => {
  pageSize.value = val
  currentPage.value = 1
}

const handleCurrentChange = (val: number) => {
  currentPage.value = val
}

const getPriorityName = (p: number) => ['低', '中', '高'][p]
const getPriorityType = (p: number) => ['info', 'warning', 'danger'][p]
const getStatusName = (s: number) => ['待完成', '已完成', '逾期', '已取消'][s]
const getStatusType = (s: number) => ['info', 'success', 'warning', 'danger'][s]

const fetchTasks = async () => {
  const res = await axios.get('/api/user/task/list', {
    headers: { Authorization: `Bearer ${localStorage.getItem('token')}` },
    params: {
      skip: (currentPage.value - 1) * pageSize.value,
      limit: pageSize.value
    }
  })
  tasks.value = res.data.items || []
  total.value = res.data.total || 0
}

onMounted(fetchTasks)

watch([currentPage, pageSize], fetchTasks)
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
</style>
