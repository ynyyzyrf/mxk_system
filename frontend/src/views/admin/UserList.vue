<template>
  <div class="user-list">
    <el-card>
      <template #header>
        <div class="card-header">
          <span>用戶管理</span>
        </div>
      </template>

      <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 10px;">
        <div style="display: flex; align-items: center; gap: 10px;">
          <el-input
            v-model="keyword"
            clearable
            placeholder="搜索用戶名"
            style="width: 320px"
            @keyup.enter="handleSearch"
            @clear="handleClear"
          >
            <template #append>
              <el-button type="primary" @click="handleSearch">搜索</el-button>
            </template>
          </el-input>
        </div>
        <div style="display: flex; align-items: center; gap: 10px;"></div>
      </div>
      
      <el-table :data="users" style="width: 100%">
        <el-table-column label="用戶">
          <template #default="{ row }">
            {{ row.nickname || row.username }}
          </template>
        </el-table-column>
        <el-table-column prop="level" label="層級" />
        <el-table-column prop="ecosystem" label="所屬部門" />
        <el-table-column prop="superior" label="上級" />
        <el-table-column prop="role" label="角色">
          <template #default="{ row }">
            <el-tag :type="row.role === 1 ? 'danger' : 'info'">
              {{ row.role === 1 ? '管理員' : '普通用戶' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="status" label="狀態">
          <template #default="{ row }">
            <el-switch
              v-model="row.status"
              :active-value="1"
              :inactive-value="0"
              @change="handleStatusChange(row)"
            />
          </template>
        </el-table-column>
        <el-table-column label="操作" width="100">
          <template #default="{ row }">
            <el-button link type="primary" @click="handleEdit(row)">編輯角色</el-button>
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

    <el-dialog v-model="dialogVisible" title="編輯用戶角色" width="400px">
      <el-form :model="editForm" label-width="80px">
        <el-form-item label="角色">
          <el-radio-group v-model="editForm.role">
            <el-radio :label="0">普通用戶</el-radio>
            <el-radio :label="1">管理員</el-radio>
          </el-radio-group>
        </el-form-item>
        <el-form-item label="層級">
          <el-select v-model="editForm.level" placeholder="可不填" clearable style="width: 100%">
            <el-option label="4P" value="4P" />
            <el-option label="4M" value="4M" />
            <el-option label="4PB" value="4PB" />
            <el-option label="4PC" value="4PC" />
            <el-option label="5M" value="5M" />
            <el-option label="6M" value="6M" />
          </el-select>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" @click="submitEdit">確定</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import axios from 'axios'
import { ElMessage } from 'element-plus'

const users = ref<any[]>([])
const currentPage = ref(1)
const pageSize = ref(10)
const total = ref(0)
const dialogVisible = ref(false)
const editForm = ref<{ user_id: number; role: number; level: string }>({ user_id: 0, role: 0, level: '' })
const keyword = ref('')

const fetchUsers = async () => {
  try {
    const res = await axios.get('/api/admin/user/list', {
      headers: { Authorization: `Bearer ${localStorage.getItem('token')}` },
      params: {
        skip: (currentPage.value - 1) * pageSize.value,
        limit: pageSize.value,
        keyword: keyword.value.trim() ? keyword.value.trim() : undefined
      }
    })
    
    // 兼容處理
    if (Array.isArray(res.data)) {
      users.value = res.data
      total.value = res.data.length
    } else {
      users.value = res.data.items || []
      total.value = res.data.total || 0
    }
  } catch (error) {
    console.error('Fetch users error:', error)
    ElMessage.error('獲取用戶列表失敗')
  }
}

const handleSearch = () => {
  currentPage.value = 1
  fetchUsers()
}

const handleClear = () => {
  currentPage.value = 1
  fetchUsers()
}

const handleSizeChange = (val: number) => {
  pageSize.value = val
  currentPage.value = 1
  fetchUsers()
}

const handleCurrentChange = (val: number) => {
  currentPage.value = val
  fetchUsers()
}

const handleEdit = (row: any) => {
  editForm.value = { user_id: row.user_id, role: row.role, level: String(row.level || '') }
  dialogVisible.value = true
}

const handleStatusChange = async (row: any) => {
  try {
    await axios.put(`/api/admin/user/edit/${row.user_id}`, { status: row.status }, {
      headers: { Authorization: `Bearer ${localStorage.getItem('token')}` }
    })
    ElMessage.success('狀態更新成功')
  } catch (error) {
    ElMessage.error('狀態更新失敗')
    row.status = row.status === 1 ? 0 : 1
  }
}

const submitEdit = async () => {
  try {
    await axios.put(`/api/admin/user/edit/${editForm.value.user_id}`, {
      role: editForm.value.role,
      level: editForm.value.level ? editForm.value.level : null,
    }, {
      headers: { Authorization: `Bearer ${localStorage.getItem('token')}` }
    })
    ElMessage.success('角色更新成功')
    dialogVisible.value = false
    fetchUsers()
  } catch (error) {
    ElMessage.error('角色更新失敗')
  }
}

onMounted(fetchUsers)
</script>
