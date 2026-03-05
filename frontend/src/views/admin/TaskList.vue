<template>
  <div class="admin-task">
    <el-card>
      <template #header>
        <div class="card-header">
          <span>任務分配</span>
        </div>
      </template>
      
      <el-form :model="taskForm" label-width="100px" style="max-width: 600px">
        <el-form-item label="任務名稱" required>
          <el-input v-model="taskForm.task_name" placeholder="請輸入任務名稱" />
        </el-form-item>
        <el-form-item label="選擇用戶" required>
          <div style="width: 100%">
            <el-button type="primary" plain style="width: 100%" @click="selectorVisible = true">
              請選擇
            </el-button>
            <div v-if="taskForm.selected_user_names.length || taskForm.selected_tag_keys.length" style="margin-top: 10px">
              <div style="display: flex; flex-wrap: wrap; gap: 6px">
                <el-tag v-for="u in taskForm.selected_user_names" :key="`u:${u}`" closable @close="removeSelectedUser(u)">
                  {{ u }}
                </el-tag>
                <el-tag v-for="k in taskForm.selected_tag_keys" :key="`t:${k}`" type="info" closable @close="removeSelectedTag(k)">
                  {{ k }}
                </el-tag>
              </div>
            </div>
          </div>
        </el-form-item>
        <el-form-item label="選擇模板" required>
          <el-select v-model="taskForm.template_id" placeholder="請選擇模板" style="width: 100%">
            <el-option
              v-for="tpl in templates"
              :key="tpl.template_id"
              :label="tpl.template_name"
              :value="tpl.template_id"
            />
          </el-select>
        </el-form-item>
        <el-form-item label="截止日期" required>
          <el-date-picker
            v-model="taskForm.deadline"
            type="datetime"
            placeholder="選擇截止日期"
            style="width: 100%"
          />
        </el-form-item>
        <el-form-item label="優先級">
          <el-select v-model="taskForm.priority" style="width: 100%">
            <el-option label="低" :value="0" />
            <el-option label="中" :value="1" />
            <el-option label="高" :value="2" />
          </el-select>
        </el-form-item>
        <el-form-item label="任務描述">
          <el-input v-model="taskForm.task_desc" type="textarea" />
        </el-form-item>
        <el-form-item label="參考圖片">
          <el-upload
            class="image-uploader"
            action="/api/user/upload"
            :show-file-list="false"
            :on-success="handleUploadSuccess"
            :headers="uploadHeaders"
          >
            <img v-if="taskForm.task_image" :src="taskForm.task_image" class="preview-image" />
            <el-icon v-else class="uploader-icon"><Plus /></el-icon>
          </el-upload>
          <div class="upload-tip">上傳一張圖片供用戶填寫時參考</div>
        </el-form-item>
        <el-form-item>
          <el-button type="primary" :loading="assigning" :disabled="assigning" @click="handleAssign">分配任務</el-button>
        </el-form-item>
      </el-form>

      <el-divider />

      <h3>已分配任務</h3>
      <el-table :data="allTasks" style="width: 100%">
        <el-table-column prop="task_name" label="任務名稱" />
        <el-table-column label="分配給">
          <template #default="{ row }">
            {{ row.target_user?.nickname || row.target_user?.username }}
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
    <RmsUserSelector
      v-model="selectorVisible"
      v-model:selectedTagKeys="taskForm.selected_tag_keys"
      v-model:selectedUserNames="taskForm.selected_user_names"
    />
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, watch } from 'vue'
import axios from 'axios'
import { ElLoading, ElMessage } from 'element-plus'
import { Plus } from '@element-plus/icons-vue'
import RmsUserSelector from '@/components/RmsUserSelector.vue'

const templates = ref([])
const allTasks = ref([])
const currentPage = ref(1)
const pageSize = ref(10)
const total = ref(0)
const selectorVisible = ref(false)
const assigning = ref(false)
const taskForm = ref({
  task_name: '',
  template_id: '',
  selected_tag_keys: [] as string[],
  selected_user_names: [] as string[],
  deadline: '',
  priority: 1,
  task_desc: '',
  task_image: ''
})

// 監聽模板選擇，自動填充默認任務名稱
watch(() => taskForm.value.template_id, (newVal) => {
  if (newVal && !taskForm.value.task_name) {
    const tpl = templates.value.find((t: any) => t.template_id === newVal)
    if (tpl) {
      const dateStr = new Date().toISOString().split('T')[0]
      taskForm.value.task_name = `${(tpl as any).template_name}_${dateStr}`
    }
  }
})

const uploadHeaders = {
  Authorization: `Bearer ${localStorage.getItem('token')}`
}

const handleUploadSuccess = (res: any) => {
  taskForm.value.task_image = res.url
  ElMessage.success('圖片上傳成功')
}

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
const getStatusName = (s: number) => ['待完成', '已完成', '逾期', '已取消'][s]
const getStatusType = (s: number) => ['info', 'success', 'warning', 'danger'][s]

const fetchData = async () => {
  try {
    const headers = { Authorization: `Bearer ${localStorage.getItem('token')}` }
    const [tRes, taskRes] = await Promise.all([
      axios.get('/api/admin/template/list', { headers }),
      axios.get('/api/admin/task/list', {
        headers,
        params: {
          skip: (currentPage.value - 1) * pageSize.value,
          limit: pageSize.value
        }
      })
    ])
    templates.value = tRes.data
    
    // 兼容處理：如果後端未重啟返回的是數組，則直接使用；如果是分頁對象，則取 items
    if (Array.isArray(taskRes.data)) {
      allTasks.value = taskRes.data
      total.value = taskRes.data.length
    } else {
      allTasks.value = taskRes.data.items || []
      total.value = taskRes.data.total || 0
    }
  } catch (error: any) {
    console.error('Fetch error:', error)
    ElMessage.error('數據加載失敗')
  }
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

const handleAssign = async () => {
  if (assigning.value) return
  let loading: ReturnType<typeof ElLoading.service> | undefined
  try {
    if (!taskForm.value.task_name || !taskForm.value.template_id || !taskForm.value.deadline) {
      ElMessage.warning('請填寫完整信息')
      return
    }

    if (taskForm.value.selected_tag_keys.length === 0 && taskForm.value.selected_user_names.length === 0) {
      ElMessage.warning('請選擇可見範圍')
      return
    }

    assigning.value = true
    loading = ElLoading.service({ lock: true, text: '當前數據量較大，請您耐心等待' })
    const res = await axios.post('/api/admin/task/assign_bulk', taskForm.value, {
      headers: {
        Authorization: `Bearer ${localStorage.getItem('token')}`,
        'x-external-token': localStorage.getItem('external_token') || '',
      }
    })
    const created = Number(res.data?.created ?? 0)
    ElMessage.success(created > 0 ? `成功分配給 ${created} 位用戶` : '已提交分配請求')
    await fetchData()
    // 清空表單
    taskForm.value = {
      task_name: '',
      template_id: '',
      selected_tag_keys: [],
      selected_user_names: [],
      deadline: '',
      priority: 1,
      task_desc: '',
      task_image: ''
    }
  } catch (error: any) {
    console.error('Assign error:', error)
    const msg = error.response?.data?.detail || error.message || '分配失敗'
    ElMessage.error(msg)
  } finally {
    if (loading) loading.close()
    assigning.value = false
  }
}

const removeSelectedUser = (u: string) => {
  taskForm.value.selected_user_names = taskForm.value.selected_user_names.filter(x => x !== u)
}

const removeSelectedTag = (k: string) => {
  taskForm.value.selected_tag_keys = taskForm.value.selected_tag_keys.filter(x => x !== k)
}

onMounted(fetchData)
</script>

<style scoped>
.upload-tip {
  font-size: 12px;
  color: #909399;
  margin-top: 5px;
  line-height: 1.2;
}

.image-uploader {
  border: 1px dashed #d9d9d9;
  border-radius: 6px;
  cursor: pointer;
  position: relative;
  overflow: hidden;
  width: 178px;
  height: 178px;
  display: flex;
  justify-content: center;
  align-items: center;
}

.image-uploader:hover {
  border-color: #409eff;
}

.uploader-icon {
  font-size: 28px;
  color: #8c939d;
  width: 178px;
  height: 178px;
  text-align: center;
  line-height: 178px;
}

.preview-image {
  width: 178px;
  height: 178px;
  display: block;
  object-fit: contain;
}
</style>
