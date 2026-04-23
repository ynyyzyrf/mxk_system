<template>
  <div class="template-dashboard">
    <!-- Filters -->
    <div class="filter-section">
      <div class="filter-item">
        <span class="filter-label">選擇模板：</span>
        <el-select v-model="filters.template_id" placeholder="全部模板" clearable filterable @change="handleTemplateChange" style="width: 200px">
          <el-option v-for="tpl in templates" :key="tpl.template_id" :label="tpl.template_name" :value="tpl.template_id" />
        </el-select>
      </div>
      <div class="filter-item">
        <span class="filter-label">選擇任務：</span>
        <div class="task-picker">
          <el-button type="primary" plain :disabled="!filters.template_id" @click="openTaskPicker">選擇任務</el-button>
          <div v-if="!filters.template_id" class="task-picker-hint">請先選擇模板</div>
          <div v-else-if="selectedTaskKeys.length" class="task-picker-summary">
            <span>已選 {{ selectedTaskKeys.length }} 個</span>
            <el-button link type="primary" @click="clearSelectedTasks">清空</el-button>
          </div>
          <div v-else class="task-picker-hint">未選擇（默認統計該模板全部任務）</div>
        </div>
      </div>
      <div class="filter-item">
        <span class="filter-label">身份標籤：</span>
        <el-checkbox-group v-model="filters.levels" @change="fetchData">
          <el-checkbox-button v-for="tag in levelTags" :key="tag" :label="tag">{{ tag }}</el-checkbox-button>
        </el-checkbox-group>
      </div>
      <div class="filter-item">
        <span class="filter-label">完成狀態：</span>
        <el-radio-group v-model="filters.status" @change="fetchData">
          <el-radio-button :label="null">全部</el-radio-button>
          <el-radio-button :label="1">已完成</el-radio-button>
          <el-radio-button :label="0">未完成</el-radio-button>
        </el-radio-group>
      </div>
    </div>

    <!-- Summary Cards -->
    <el-row :gutter="20" class="summary-cards">
      <el-col :span="12">
        <el-card shadow="hover" class="stat-card">
          <div class="stat-title">總成員數</div>
          <div class="stat-value">{{ stats.total_members }}</div>
          <div class="stat-desc">篩選條件內成員</div>
        </el-card>
      </el-col>
      <el-col :span="12">
        <el-card shadow="hover" class="stat-card">
          <div class="stat-title">整體完成率</div>
          <div class="stat-value text-success">{{ Math.round(stats.overall_completion_rate * 100) }}%</div>
          <div class="stat-desc">平均完成度</div>
        </el-card>
      </el-col>
    </el-row>

    <!-- Charts -->
    <el-row :gutter="20" class="charts-row">
      <el-col :span="24">
        <el-card shadow="hover" class="chart-card">
          <template #header>
            <div class="chart-header">身份標籤分佈</div>
          </template>
          <div ref="pieChartRef" class="chart-container"></div>
        </el-card>
      </el-col>
    </el-row>

    <el-dialog v-model="taskDialogVisible" title="選擇任務" width="820px">
      <div class="task-dialog-toolbar">
        <el-button type="primary" plain @click="selectAllTasks">全選</el-button>
        <el-input v-model="taskSearch" placeholder="搜索任務名稱" clearable />
      </div>
      <el-table
        ref="taskTableRef"
        :data="filteredTaskGroups"
        v-loading="taskGroupsLoading"
        height="420"
        row-key="task_key"
        :reserve-selection="true"
        @selection-change="handleTaskSelectionChange"
      >
        <el-table-column type="selection" width="50" />
        <el-table-column prop="task_name" label="任務名稱" min-width="240" />
        <el-table-column label="發佈時間" width="170">
          <template #default="{ row }">{{ formatDateTime(row.publish_time) }}</template>
        </el-table-column>
        <el-table-column label="截止日期" width="170">
          <template #default="{ row }">{{ formatDateTime(row.deadline) }}</template>
        </el-table-column>
        <el-table-column prop="total_count" label="派發人數" width="100" />
        <el-table-column prop="completed_count" label="已完成" width="80" />
      </el-table>
      <template #footer>
        <el-button @click="taskDialogVisible = false">取消</el-button>
        <el-button type="primary" @click="confirmSelectedTasks">確定</el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="levelUserDialogVisible" :title="levelUserDialogTitle" width="760px">
      <el-table :data="levelUserRows" v-loading="levelUserLoading" height="420" row-key="user_id">
        <el-table-column prop="member_name" label="成員" min-width="220" />
        <el-table-column prop="level_tag" label="身份標籤" width="110" />
        <el-table-column prop="total_count" label="任務數" width="90" />
        <el-table-column prop="completed_count" label="已完成" width="90" />
        <el-table-column label="完成率" width="110">
          <template #default="{ row }">{{ Math.round((row.completion_rate || 0) * 100) }}%</template>
        </el-table-column>
      </el-table>
      <div style="display:flex;justify-content:flex-end;margin-top:12px">
        <el-pagination
          :current-page="levelUserPage"
          :page-size="levelUserPageSize"
          :total="levelUserTotal"
          background
          layout="prev, pager, next, total"
          @current-change="handleLevelUserPageChange"
        />
      </div>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { computed, nextTick, ref, onMounted, onBeforeUnmount, watch } from 'vue'
import axios from 'axios'
import { ElMessage } from 'element-plus'
import * as echarts from 'echarts'

const templates = ref<any[]>([])
const levelTags = ['4P', '4M', '5M', '6M']

const filters = ref({
  template_id: null as number | null,
  task_keys: [] as string[],
  levels: [] as string[],
  status: null as number | null
})

const stats = ref({
  total_members: 0,
  overall_completion_rate: 0,
  best_performance_label: '',
  best_performance_rate: 0,
  needs_improvement_label: '',
  needs_improvement_rate: 0,
  level_distribution: {} as Record<string, number>,
})

const pieChartRef = ref<HTMLElement | null>(null)
let pieChart: echarts.ECharts | null = null

const taskDialogVisible = ref(false)
const taskGroupsLoading = ref(false)
const taskGroups = ref<any[]>([])
const taskSearch = ref('')
const selectedTaskKeys = ref<string[]>([])
const pendingSelectedTaskKeys = ref<string[]>([])
const taskTableRef = ref<any>(null)

const levelUserDialogVisible = ref(false)
const levelUserLoading = ref(false)
const levelUserRows = ref<any[]>([])
const levelUserTotal = ref(0)
const levelUserPage = ref(1)
const levelUserPageSize = ref(20)
const selectedLevelForUsers = ref('')

const levelUserDialogTitle = computed(() => {
  const lvl = selectedLevelForUsers.value
  return lvl ? `${lvl} 人員明細` : '人員明細'
})

const filteredTaskGroups = computed(() => {
  const q = taskSearch.value.trim().toLowerCase()
  if (!q) return taskGroups.value
  return taskGroups.value.filter((t) => String(t.task_name || '').toLowerCase().includes(q))
})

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

const fetchTemplates = async () => {
  try {
    const res = await axios.get('/api/admin/template/options', {
      headers: { Authorization: `Bearer ${localStorage.getItem('token')}` }
    })
    if (Array.isArray(res.data)) {
      templates.value = res.data
    } else {
      templates.value = res.data.items || []
    }
  } catch (error) {
    console.error('Failed to fetch templates:', error)
  }
}

const fetchTaskGroups = async () => {
  if (!filters.value.template_id) return
  taskGroupsLoading.value = true
  try {
    const res = await axios.get('/api/admin/dashboard/task-groups', {
      params: { template_id: filters.value.template_id, skip: 0, limit: 200 },
      headers: { Authorization: `Bearer ${localStorage.getItem('token')}` }
    })
    taskGroups.value = res.data.items || []
  } catch (error: any) {
    const msg = error.response?.data?.detail || error.message || '獲取任務列表失敗'
    ElMessage.error(msg)
  } finally {
    taskGroupsLoading.value = false
  }
}

const applyPendingSelectionToTable = async () => {
  await nextTick()
  const table = taskTableRef.value
  if (!table) return
  table.clearSelection()
  const keySet = new Set(pendingSelectedTaskKeys.value)
  for (const row of taskGroups.value) {
    if (keySet.has(String(row.task_key))) {
      table.toggleRowSelection(row, true)
    }
  }
}

const openTaskPicker = async () => {
  if (!filters.value.template_id) {
    ElMessage.warning('請先選擇模板')
    return
  }
  taskDialogVisible.value = true
  taskSearch.value = ''
  await fetchTaskGroups()
  if (selectedTaskKeys.value.length > 0) {
    pendingSelectedTaskKeys.value = [...selectedTaskKeys.value]
    await applyPendingSelectionToTable()
  } else {
    selectAllTasks()
  }
}

const handleTaskSelectionChange = (rows: any[]) => {
  pendingSelectedTaskKeys.value = rows.map((r) => String(r.task_key))
}

const selectAllTasks = async () => {
  taskSearch.value = ''
  pendingSelectedTaskKeys.value = taskGroups.value.map((t) => String(t.task_key))
  await applyPendingSelectionToTable()
}

const confirmSelectedTasks = () => {
  selectedTaskKeys.value = [...pendingSelectedTaskKeys.value]
  taskDialogVisible.value = false
  fetchData()
}

const clearSelectedTasks = () => {
  selectedTaskKeys.value = []
  pendingSelectedTaskKeys.value = []
  fetchData()
}

const handleTemplateChange = async () => {
  selectedTaskKeys.value = []
  pendingSelectedTaskKeys.value = []
  await fetchData()
}

const fetchData = async () => {
  try {
    const params: any = {}
    if (filters.value.template_id) params.template_id = filters.value.template_id
    if (filters.value.levels.length > 0) params.level = filters.value.levels.join(',')
    if (filters.value.status !== null) params.status = filters.value.status
    if (selectedTaskKeys.value.length > 0 && selectedTaskKeys.value.length !== taskGroups.value.length) params.task_keys = selectedTaskKeys.value.join(',')

    const res = await axios.get('/api/admin/dashboard/stats', {
      params,
      headers: { Authorization: `Bearer ${localStorage.getItem('token')}` }
    })
    stats.value = res.data
    updateCharts()
  } catch (error: any) {
    const msg = error.response?.data?.detail || error.message || '獲取統計數據失敗'
    ElMessage.error(msg)
  }
}

const fetchLevelUsers = async () => {
  if (!selectedLevelForUsers.value) return
  levelUserLoading.value = true
  try {
    const params: any = {
      level: selectedLevelForUsers.value,
      skip: (levelUserPage.value - 1) * levelUserPageSize.value,
      limit: levelUserPageSize.value,
    }
    if (filters.value.template_id) params.template_id = filters.value.template_id
    if (filters.value.status !== null) params.status = filters.value.status
    if (selectedTaskKeys.value.length > 0 && selectedTaskKeys.value.length !== taskGroups.value.length) params.task_keys = selectedTaskKeys.value.join(',')

    const res = await axios.get('/api/admin/dashboard/level-users', {
      params,
      headers: { Authorization: `Bearer ${localStorage.getItem('token')}` }
    })
    levelUserRows.value = res.data.items || []
    levelUserTotal.value = Number(res.data.total || 0)
  } catch (error: any) {
    const msg = error.response?.data?.detail || error.message || '獲取人員明細失敗'
    ElMessage.error(msg)
  } finally {
    levelUserLoading.value = false
  }
}

const openLevelUsers = async (level: string) => {
  selectedLevelForUsers.value = level
  levelUserPage.value = 1
  levelUserDialogVisible.value = true
  await fetchLevelUsers()
}

const handleLevelUserPageChange = async (page: number) => {
  levelUserPage.value = page
  await fetchLevelUsers()
}

const updateCharts = () => {
  if (pieChartRef.value) {
    if (!pieChart) pieChart = echarts.init(pieChartRef.value)
    const pieData = Object.entries(stats.value.level_distribution).map(([name, value]) => ({ name, value }))
    pieChart.setOption({
      tooltip: { trigger: 'item' },
      legend: { bottom: '0%', left: 'center' },
      series: [
        {
          type: 'pie',
          radius: ['40%', '70%'],
          avoidLabelOverlap: false,
          itemStyle: {
            borderRadius: 10,
            borderColor: '#fff',
            borderWidth: 2
          },
          label: { show: false, position: 'center' },
          emphasis: {
            label: { show: true, fontSize: 20, fontWeight: 'bold' }
          },
          labelLine: { show: false },
          data: pieData.length > 0 ? pieData : [{ name: '暫無數據', value: 0 }]
        }
      ]
    })
    pieChart.off('click')
    pieChart.on('click', (params: any) => {
      const lvl = String(params?.name || '')
      const val = Number(params?.value || 0)
      if (!levelTags.includes(lvl as any)) return
      if (val <= 0) return
      openLevelUsers(lvl)
    })
  }
}

const handleResize = () => {
  pieChart?.resize()
}

onMounted(async () => {
  await fetchTemplates()
  await fetchData()
  window.addEventListener('resize', handleResize)
})

onBeforeUnmount(() => {
  window.removeEventListener('resize', handleResize)
  pieChart?.dispose()
})
</script>

<style scoped>
.template-dashboard {
  padding: 10px;
  background-color: transparent;
  min-height: calc(100vh - 160px);
}

.filter-section {
  background: #fff;
  padding: 20px;
  border-radius: 8px;
  margin-bottom: 20px;
  display: flex;
  flex-direction: column;
  gap: 15px;
}

.filter-item {
  display: flex;
  align-items: center;
}

.filter-label {
  width: 90px;
  font-weight: bold;
  color: #606266;
}

.task-picker {
  display: flex;
  align-items: center;
  gap: 12px;
}

.task-picker-hint {
  color: #909399;
  font-size: 12px;
}

.task-picker-summary {
  display: flex;
  align-items: center;
  gap: 6px;
  color: #606266;
  font-size: 12px;
}

.task-dialog-toolbar {
  margin-bottom: 12px;
  display: flex;
  justify-content: flex-end;
  gap: 10px;
}

.summary-cards {
  margin-bottom: 20px;
}

.stat-card {
  text-align: center;
  border-radius: 8px;
}

.stat-title {
  font-size: 14px;
  color: #909399;
  margin-bottom: 10px;
}

.stat-value {
  font-size: 32px;
  font-weight: bold;
  margin-bottom: 10px;
}

.stat-desc {
  font-size: 12px;
  color: #c0c4cc;
}

.text-success { color: #67c23a; }
.text-warning { color: #e6a23c; }
.text-purple { color: #8e71c7; }

.charts-row {
  display: flex;
  align-items: stretch;
}

.chart-card {
  border-radius: 8px;
  height: 100%;
}

.chart-header {
  font-weight: bold;
}

.chart-container {
  height: 300px;
}
</style>
