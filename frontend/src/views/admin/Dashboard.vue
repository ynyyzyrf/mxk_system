<template>
  <div class="dashboard-page">
    <el-tabs v-model="activeTab" class="dashboard-tabs">
      <el-tab-pane label="圖表看板" name="chart">
        <TemplateDashboard />
      </el-tab-pane>
      <el-tab-pane label="表格看板" name="table">
        <el-card>
          <template #header>
            <div class="card-header">
              <span>數據看板</span>
              <div class="header-actions">
                <el-input
                  v-model="memberKeyword"
                  clearable
                  placeholder="搜索成員姓名"
                  style="width: 320px"
                  @keyup.enter="handleSearch"
                  @clear="handleClear"
                >
                  <template #append>
                    <el-button type="primary" @click="handleSearch">搜索</el-button>
                  </template>
                </el-input>
                <span class="filter-label">層級標簽</span>
                <el-select
                  v-model="selectedLevel"
                  placeholder="全部"
                  clearable
                  size="small"
                  style="width: 160px"
                  @change="handleLevelChange"
                >
                  <el-option v-for="tag in levelTags" :key="tag" :label="tag" :value="tag" />
                </el-select>
              </div>
            </div>
          </template>

          <el-table :data="rows" v-loading="loading" style="width: 100%">
        <el-table-column prop="member_name" label="成員姓名" min-width="140" />
        <el-table-column prop="level_tag" label="層級標簽" width="120">
          <template #default="{ row }">
            <el-tag v-if="row.level_tag" type="warning" effect="light">{{ row.level_tag }}</el-tag>
            <span v-else>-</span>
          </template>
        </el-table-column>
        <el-table-column label="完成率" min-width="220">
          <template #default="{ row }">
            <div class="rate-wrap">
              <el-progress
                :percentage="Math.round((row.completion_rate || 0) * 100)"
                :stroke-width="12"
                :show-text="false"
              />
              <span class="rate-text">{{ Math.round((row.completion_rate || 0) * 100) }}%</span>
            </div>
            <div class="rate-sub">{{ row.completed_count }} / {{ row.total_count }}</div>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="100" fixed="right">
          <template #default="{ row }">
            <el-button type="primary" link @click="openMemberTasks(row)">查看</el-button>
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
            @size-change="fetchData"
            @current-change="fetchData"
          />
        </div>
        </el-card>
        <el-dialog v-model="memberDialogVisible" title="成員任務" width="900px">
          <div class="member-dialog-header">
            <span class="member-dialog-title">{{ memberDialogTitle }}</span>
          </div>
          <el-table :data="memberTasks" v-loading="memberTasksLoading" style="width: 100%">
            <el-table-column prop="task_name" label="任務名稱" min-width="240" />
            <el-table-column label="模板" min-width="160">
              <template #default="{ row }">{{ row.template?.template_name || '-' }}</template>
            </el-table-column>
            <el-table-column label="發佈時間" width="170">
              <template #default="{ row }">{{ formatDateTime(row.create_time) }}</template>
            </el-table-column>
            <el-table-column label="截止日期" width="170">
              <template #default="{ row }">{{ formatDateTime(row.deadline) }}</template>
            </el-table-column>
            <el-table-column label="狀態" width="120">
              <template #default="{ row }">
                <el-tag :type="getStatusType(row.status)">{{ getStatusName(row.status) }}</el-tag>
              </template>
            </el-table-column>
          </el-table>
          <div class="member-dialog-pagination">
            <el-pagination
              v-model:current-page="memberPage"
              v-model:page-size="memberPageSize"
              :page-sizes="[10, 20, 50, 100]"
              layout="total, sizes, prev, pager, next, jumper"
              :total="memberTotal"
              @size-change="fetchMemberTasks"
              @current-change="fetchMemberTasks"
            />
          </div>
          <template #footer>
            <el-button @click="memberDialogVisible = false">關閉</el-button>
          </template>
        </el-dialog>
      </el-tab-pane>
    </el-tabs>
  </div>
</template>

<script setup lang="ts">
import { onMounted, ref } from 'vue'
import axios from 'axios'
import { ElMessage } from 'element-plus'
import TemplateDashboard from './TemplateDashboard.vue'

const activeTab = ref('chart')
const loading = ref(false)
const rows = ref<any[]>([])
const selectedLevel = ref<string | null>('全部')
const memberKeyword = ref('')
const total = ref(0)
const currentPage = ref(1)
const pageSize = ref(10)

const levelTags = ['全部', '4P', '4M', '4PB', '4PC', '5M', '6M']

const memberDialogVisible = ref(false)
const memberDialogTitle = ref('')
const currentMemberId = ref<number | null>(null)
const memberTasksLoading = ref(false)
const memberTasks = ref<any[]>([])
const memberTotal = ref(0)
const memberPage = ref(1)
const memberPageSize = ref(10)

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

const getStatusName = (s: number) => ['待完成', '已完成', '逾期', '已取消'][s] || '-'
const getStatusType = (s: number) => ['info', 'success', 'warning', 'danger'][s] || 'info'

const fetchData = async () => {
  loading.value = true
  try {
    const skip = (currentPage.value - 1) * pageSize.value
    const kw = memberKeyword.value.trim()
    const res = await axios.get('/api/admin/dashboard/member-completion', {
      params: {
        skip,
        limit: pageSize.value,
        level: selectedLevel.value && selectedLevel.value !== '全部' ? selectedLevel.value : undefined,
        keyword: kw ? kw : undefined,
        memberKeyword: kw ? kw : undefined
      },
      headers: { Authorization: `Bearer ${localStorage.getItem('token')}` }
    })
    rows.value = res.data.items || []
    total.value = res.data.total || 0
  } catch (error: any) {
    const msg = error.response?.data?.detail || error.message || '獲取看板數據失敗'
    ElMessage.error(msg)
  } finally {
    loading.value = false
  }
}

onMounted(() => {
  fetchData()
})

const openMemberTasks = async (row: any) => {
  currentMemberId.value = Number(row.user_id)
  memberDialogTitle.value = row.member_name ? `${row.member_name}（${row.level_tag || '-'}）` : '成員任務'
  memberDialogVisible.value = true
  memberPage.value = 1
  await fetchMemberTasks()
}

const fetchMemberTasks = async () => {
  if (!currentMemberId.value) return
  memberTasksLoading.value = true
  try {
    const skip = (memberPage.value - 1) * memberPageSize.value
    const res = await axios.get('/api/admin/dashboard/member-tasks', {
      params: {
        user_id: currentMemberId.value,
        skip,
        limit: memberPageSize.value,
      },
      headers: { Authorization: `Bearer ${localStorage.getItem('token')}` }
    })
    memberTasks.value = res.data.items || []
    memberTotal.value = res.data.total || 0
  } catch (error: any) {
    const msg = error.response?.data?.detail || error.message || '獲取成員任務失敗'
    ElMessage.error(msg)
  } finally {
    memberTasksLoading.value = false
  }
}

const handleLevelChange = () => {
  currentPage.value = 1
  fetchData()
}

const handleSearch = () => {
  currentPage.value = 1
  fetchData()
}

const handleClear = () => {
  currentPage.value = 1
  fetchData()
}
</script>

<style scoped>
.dashboard-page .card-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.header-actions {
  display: flex;
  align-items: center;
  gap: 10px;
}

.filter-label {
  color: #666;
  font-size: 13px;
}

.rate-wrap {
  display: flex;
  align-items: center;
  gap: 10px;
}

.rate-wrap :deep(.el-progress) {
  flex: 1;
}

.rate-text {
  min-width: 42px;
  color: #5856d6;
  font-weight: 600;
}

.rate-sub {
  margin-top: 4px;
  color: #999;
  font-size: 12px;
}

.pagination-container {
  margin-top: 20px;
  display: flex;
  justify-content: flex-end;
}

.member-dialog-header {
  margin-bottom: 12px;
  color: #606266;
  font-size: 13px;
}

.member-dialog-title {
  font-weight: 600;
}

.member-dialog-pagination {
  margin-top: 16px;
  display: flex;
  justify-content: flex-end;
}

.status-dot {
  display: inline-block;
  width: 12px;
  height: 12px;
  border-radius: 50%;
  border: 2px solid #dcdfe6;
  background-color: #fff;
}

.status-dot.done {
  border-color: #67c23a;
  background-color: #67c23a;
  box-shadow: 0 0 0 3px rgba(103, 194, 58, 0.15);
}

.status-dot.pending {
  border-color: #dcdfe6;
  background-color: #fff;
}
</style>
