<template>
  <el-dialog
    :model-value="modelValue"
    title="選擇用戶"
    width="900px"
    @close="emit('update:modelValue', false)"
  >
    <div class="user-transfer">
      <div class="transfer-panel">
        <div class="panel-header">
          <span>請選擇</span>
          <el-button type="primary" link size="small" :disabled="!hasAnySourceChecked" @click="addAllVisible">
            全選
          </el-button>
        </div>

        <div class="panel-filter">
          <div style="display: flex; gap: 8px;">
            <el-input
              v-model="query"
              placeholder="請輸入搜尋內容"
              clearable
              size="small"
              @keyup.enter="handleSearch"
            />
            <el-button type="primary" size="small" :disabled="loadingSearch || query.trim().length === 0" @click="handleSearch">
              搜索
            </el-button>
          </div>
        </div>

        <div class="panel-body">
          <div class="block-title">從 RMS 的標籤篩選</div>
          <el-skeleton v-if="loadingLabelGroups" :rows="5" animated />
          <el-checkbox-group v-else v-model="selectedTagKeysProxy">
            <div v-if="rmsLabels.length === 0" class="empty-text">無數據</div>
            <div v-else class="tag-grid">
              <el-checkbox v-for="l in rmsLabels" :key="l.name" :label="l.name">
                {{ l.name }}<span class="muted">（{{ (l.employees || []).length }}）</span>
              </el-checkbox>
            </div>
          </el-checkbox-group>

          <div class="block-title">人員</div>
          <div class="sub-title">搜尋結果</div>
          <el-scrollbar height="200px">
            <div v-if="query.trim().length === 0" class="empty-text">請輸入搜尋內容</div>
            <div v-else-if="loadingSearch" class="empty-text">載入中...</div>
            <div v-else-if="searchItems.length === 0" class="empty-text">無數據</div>
            <el-checkbox-group v-else v-model="selectedUserNamesProxy">
              <div v-for="u in searchItems" :key="`search:${u.key}`" class="check-row">
                <el-checkbox :label="u.key">{{ u.label }}</el-checkbox>
              </div>
            </el-checkbox-group>
            <div v-if="hasMoreSearch && !loadingSearch" class="load-more">
              <el-button type="primary" link size="small" @click="loadMoreSearch">加載更多</el-button>
            </div>
          </el-scrollbar>

          <div class="sub-title">標籤展開</div>
          <el-scrollbar height="200px">
            <div v-if="filteredTagEmployees.length === 0" class="empty-text">無數據</div>
            <el-checkbox-group v-else v-model="selectedUserNamesProxy">
              <div v-for="u in filteredTagEmployees" :key="`tag:${u}`" class="check-row">
                <el-checkbox :label="u">{{ u }}</el-checkbox>
              </div>
            </el-checkbox-group>
          </el-scrollbar>
        </div>
      </div>

      <div class="transfer-actions">
        <el-icon><ArrowRight /></el-icon>
      </div>

      <div class="transfer-panel">
        <div class="panel-header">
          <span>已選擇 ({{ selectedUserNamesProxy.length }})</span>
          <el-button type="danger" link size="small" :disabled="selectedUserNamesProxy.length === 0" @click="clearSelected">
            清空
          </el-button>
        </div>

        <div class="panel-filter">
          <el-input
            v-model="selectedQuery"
            placeholder="請輸入搜尋內容"
            clearable
            size="small"
          />
        </div>

        <div class="panel-body">
          <div v-if="filteredSelected.length === 0" class="empty-text">請選擇用戶</div>
          <div v-else class="selected-list">
            <div v-for="u in filteredSelected" :key="`sel:${u}`" class="selected-item">
              <span class="selected-label">{{ u }}</span>
              <el-button type="danger" circle size="small" class="remove-btn" @click="removeSelected(u)">
                <el-icon><Close /></el-icon>
              </el-button>
            </div>
          </div>
        </div>
      </div>
    </div>

    <template #footer>
      <el-button @click="emit('update:modelValue', false)">取消</el-button>
      <el-button type="primary" @click="emit('update:modelValue', false)">確認</el-button>
    </template>
  </el-dialog>
</template>

<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import axios from 'axios'
import { ArrowRight, Close } from '@element-plus/icons-vue'

type RmsLabel = { name: string; employees?: string[] }
type RmsGroup = { name: string; labels: RmsLabel[] }
type AccountUser = { userId?: string; userName?: string; email?: string; phone?: string }
const RMS_ALLOWED_LABELS = new Set(['4P', '4PB', '4PC', '5M', '6M'])

const props = defineProps<{
  modelValue: boolean
  selectedTagKeys: string[]
  selectedUserNames: string[]
}>()

const emit = defineEmits<{
  (e: 'update:modelValue', v: boolean): void
  (e: 'update:selectedTagKeys', v: string[]): void
  (e: 'update:selectedUserNames', v: string[]): void
}>()

const labelGroups = ref<RmsGroup[]>([])
const loadingLabelGroups = ref(false)

const query = ref('')
const selectedQuery = ref('')

const searchUsers = ref<AccountUser[]>([])
const loadingSearch = ref(false)
const searchSkip = ref(0)
const searchLimit = ref(100)
const hasMoreSearch = ref(false)

const backendAuthHeaders = () => {
  const headers: Record<string, string> = {}
  const token = localStorage.getItem('token')
  if (token) headers.Authorization = `Bearer ${token}`
  return headers
}

const externalAuthHeaders = () => {
  const headers: Record<string, string> = {}
  const accessToken = localStorage.getItem('external_token')
  if (accessToken) headers.Authorization = `Bearer ${accessToken}`
  return headers
}

const selectedTagKeysProxy = computed({
  get: () => props.selectedTagKeys,
  set: (v: string[]) => emit('update:selectedTagKeys', v)
})

const selectedUserNamesProxy = computed({
  get: () => props.selectedUserNames,
  set: (v: string[]) => emit('update:selectedUserNames', v)
})

const rmsLabels = computed(() => {
  const map = new Map<string, RmsLabel>()
  for (const g of labelGroups.value) {
    for (const l of g.labels || []) {
      const name = String(l.name || '').trim()
      if (!name) continue
      const employees = Array.isArray(l.employees) ? l.employees.filter(Boolean).map(e => String(e).trim()).filter(Boolean) : []
      if (!map.has(name)) {
        map.set(name, { name, employees })
      } else {
        const prev = map.get(name)!
        const merged = new Set([...(prev.employees || []), ...employees])
        map.set(name, { name, employees: Array.from(merged) })
      }
    }
  }
  return Array.from(map.values()).sort((a, b) => a.name.localeCompare(b.name))
})

const tagEmployees = computed(() => {
  const map = new Map<string, string[]>()
  for (const l of rmsLabels.value) {
    map.set(l.name, (l.employees || []).filter(Boolean))
  }
  const set = new Set<string>()
  for (const k of selectedTagKeysProxy.value) {
    const list = map.get(k) || []
    for (const e of list) set.add(String(e).trim())
  }
  return Array.from(set).filter(Boolean).sort((a, b) => a.localeCompare(b))
})

const filteredTagEmployees = computed(() => {
  const q = query.value.trim().toLowerCase()
  if (!q) return tagEmployees.value
  return tagEmployees.value.filter(n => n.toLowerCase().includes(q))
})

const searchItems = computed(() => {
  return searchUsers.value.map(u => {
    const name = (u.userName || '').trim()
    const fallback = (u.userId || '').trim()
    const key = name || fallback
    return { key, label: key }
  }).filter(i => i.key)
})

const filteredSelected = computed(() => {
  const q = selectedQuery.value.trim().toLowerCase()
  if (!q) return selectedUserNamesProxy.value
  return selectedUserNamesProxy.value.filter(n => n.toLowerCase().includes(q))
})

const hasAnySourceChecked = computed(() => filteredTagEmployees.value.length > 0 || searchItems.value.length > 0)

const clearSelected = () => {
  selectedUserNamesProxy.value = []
}

const removeSelected = (u: string) => {
  selectedUserNamesProxy.value = selectedUserNamesProxy.value.filter(x => x !== u)
}

const addAllVisible = () => {
  const set = new Set(selectedUserNamesProxy.value)
  for (const u of filteredTagEmployees.value) set.add(u)
  for (const u of searchItems.value) set.add(u.key)
  selectedUserNamesProxy.value = Array.from(set)
}

const fetchLabelGroups = async () => {
  loadingLabelGroups.value = true
  try {
    const res = await axios.get('/api/admin/rms/label-groups', { headers: backendAuthHeaders() })
    const raw = Array.isArray(res.data) ? res.data : (res.data?.items || res.data?.groups || [])
    labelGroups.value = raw.map((g: any) => ({
      name: String(g?.name ?? g?.groupName ?? '').trim(),
      labels: Array.isArray(g?.labels) ? g.labels.map((l: any) => ({
        name: String(l?.name ?? l?.labelName ?? '').trim(),
        employees: Array.isArray(l?.employees) ? l.employees.map((e: any) => String(e)) : []
      })).filter((l: any) => RMS_ALLOWED_LABELS.has(l.name)) : []
    })).filter((g: any) => g.name)
  } finally {
    loadingLabelGroups.value = false
  }
}

const fetchSearchUsers = async (reset: boolean) => {
  const keyword = query.value.trim()
  if (!keyword) {
    searchUsers.value = []
    searchSkip.value = 0
    hasMoreSearch.value = false
    return
  }
  if (loadingSearch.value) return
  loadingSearch.value = true
  try {
    const merged = reset ? [] : searchUsers.value.slice()
    let skip = reset ? 0 : merged.length
    let total = Number.POSITIVE_INFINITY
    let rounds = 0
    const limit = searchLimit.value

    while (rounds < 50 && merged.length < total) {
      const res = await axios.get('/api/admin/account/users', {
        headers: externalAuthHeaders(),
        params: { keyword, skip, limit }
      })
      const items = Array.isArray(res.data?.items) ? res.data.items : (Array.isArray(res.data) ? res.data : [])
      const nextTotal = Number(res.data?.total)
      if (!Number.isNaN(nextTotal) && nextTotal > 0) total = nextTotal
      for (const it of items) merged.push(it)
      skip = merged.length
      rounds += 1
      if (!items.length || items.length < limit) break
    }

    searchUsers.value = merged
    searchSkip.value = merged.length
    hasMoreSearch.value = merged.length < total
  } finally {
    loadingSearch.value = false
  }
}

const loadMoreSearch = async () => {
  await fetchSearchUsers(false)
}

const handleSearch = async () => {
  await fetchSearchUsers(true)
}

watch(() => query.value, (v) => {
  const q = String(v || '').trim()
  if (!q) {
    searchUsers.value = []
    searchSkip.value = 0
    hasMoreSearch.value = false
    return
  }
  searchUsers.value = []
  searchSkip.value = 0
  hasMoreSearch.value = false
})

watch(() => props.modelValue, (open) => {
  if (open && labelGroups.value.length === 0) fetchLabelGroups()
})

onMounted(() => {
  if (props.modelValue && labelGroups.value.length === 0) fetchLabelGroups()
})
</script>

<style scoped>
.user-transfer {
  display: flex;
  align-items: center;
  gap: 10px;
  height: 540px;
  width: 100%;
}

.transfer-panel {
  flex: 1;
  height: 100%;
  border: 1px solid #dcdfe6;
  border-radius: 4px;
  display: flex;
  flex-direction: column;
  background-color: #fff;
  overflow: hidden;
}

.panel-header {
  padding: 10px 15px;
  background-color: #f5f7fa;
  border-bottom: 1px solid #dcdfe6;
  display: flex;
  justify-content: space-between;
  align-items: center;
  font-weight: bold;
  font-size: 14px;
}

.panel-filter {
  padding: 10px;
  border-bottom: 1px solid #ebeef5;
}

.panel-body {
  flex: 1;
  overflow-y: auto;
  padding: 10px;
}

.transfer-actions {
  width: 40px;
  display: flex;
  justify-content: center;
  color: #909399;
}

.block-title {
  font-weight: 600;
  margin: 6px 0 8px;
}

.sub-title {
  font-size: 12px;
  color: #606266;
  margin: 10px 0 6px;
}

.muted {
  color: #909399;
}

.tag-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 8px 12px;
  padding: 4px 2px 10px;
}

.check-row {
  padding: 6px 4px;
}

.empty-text {
  text-align: center;
  color: #909399;
  padding: 20px 0;
  font-size: 13px;
}

.selected-list {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.selected-item {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 8px 10px;
  border: 1px solid #ebeef5;
  border-radius: 4px;
}

.selected-label {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.remove-btn {
  min-width: 24px;
  height: 24px;
}

.load-more {
  display: flex;
  justify-content: center;
  padding: 8px 0 2px;
}
</style>
