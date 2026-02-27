<template>
  <div class="field-transfer">
    <!-- 左側：待選字段 -->
    <div class="transfer-panel">
      <div class="panel-header">
        <span>待選字段 ({{ sourceFields.length }})</span>
        <el-button 
          type="primary" 
          link 
          size="small" 
          :disabled="filteredSourceFields.length === 0"
          @click="addAll"
        >
          全選
        </el-button>
      </div>
      
      <div class="panel-filter">
        <el-input 
          v-model="sourceQuery" 
          placeholder="搜索名稱或類型..." 
          prefix-icon="Search"
          clearable 
          size="small"
          style="margin-bottom: 8px;"
        />
        <el-select 
          v-model="selectedGroup" 
          placeholder="選擇字段組導入..." 
          size="small" 
          clearable 
          style="width: 100%"
          @change="handleGroupSelect"
        >
          <el-option 
            v-for="group in fieldGroups" 
            :key="group.group_id" 
            :label="group.group_name" 
            :value="group.group_id" 
          />
        </el-select>
      </div>

      <div class="panel-body">
        <div 
          v-for="field in filteredSourceFields" 
          :key="field.field_id" 
          class="field-item source-item"
          @click="add(field)"
        >
          <div class="field-info">
            <span class="field-name">{{ field.field_name }}</span>
            <span class="field-desc" v-if="field.field_desc">{{ field.field_desc }}</span>
          </div>
          <el-tag size="small" :type="getFieldTypeTag(field.field_type)">
            {{ getFieldTypeName(field.field_type) }}
          </el-tag>
          <el-icon class="action-icon"><Plus /></el-icon>
        </div>
        <div v-if="filteredSourceFields.length === 0" class="empty-text">無數據</div>
      </div>
    </div>

    <!-- 中間：操作按鈕 (可選，這裡簡化為直接點擊移動) -->
    <div class="transfer-actions">
      <el-icon><ArrowRight /></el-icon>
    </div>

    <!-- 右側：已選字段 (支持拖拽) -->
    <div class="transfer-panel">
      <div class="panel-header">
        <span>已選字段 ({{ modelValue.length }})</span>
        <el-button 
          type="danger" 
          link 
          size="small" 
          :disabled="modelValue.length === 0"
          @click="removeAll"
        >
          清空
        </el-button>
      </div>

      <div class="panel-filter">
        <el-input 
          v-model="targetQuery" 
          placeholder="搜索已選字段..." 
          prefix-icon="Search"
          clearable 
          size="small"
        />
      </div>

      <div class="panel-body">
        <draggable 
          v-model="localTargetFields" 
          item-key="field_id"
          class="draggable-list"
          ghost-class="ghost"
          @end="onDragEnd"
        >
          <template #item="{ element }">
            <div class="field-item target-item">
              <div class="drag-handle">
                <el-icon><Grid /></el-icon>
              </div>
              <div class="field-info">
                <span class="field-name">{{ element.field_name }}</span>
              </div>
              <el-tag size="small" :type="getFieldTypeTag(element.field_type)">
                {{ getFieldTypeName(element.field_type) }}
              </el-tag>
              <el-button 
                type="danger" 
                circle 
                size="small" 
                class="remove-btn"
                @click.stop="remove(element)"
              >
                <el-icon><Close /></el-icon>
              </el-button>
            </div>
          </template>
        </draggable>
        <div v-if="localTargetFields.length === 0" class="empty-text">請從左側添加字段</div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, watch, onMounted } from 'vue'
import { Search, Plus, Close, ArrowRight, Grid } from '@element-plus/icons-vue'
import draggable from 'vuedraggable'
import axios from 'axios'
import { ElMessage } from 'element-plus'

const props = defineProps({
  // 所有可用字段
  allFields: {
    type: Array,
    default: () => []
  },
  // 已選字段 ID 列表 (v-model)
  modelValue: {
    type: Array,
    default: () => []
  }
})

const emit = defineEmits(['update:modelValue'])

// 搜索關鍵字
const sourceQuery = ref('')
const targetQuery = ref('')

// 字段組相關
const fieldGroups = ref([])
const selectedGroup = ref('')

// 獲取所有字段組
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

// 選擇字段組後，批量添加字段
const handleGroupSelect = (groupId: any) => {
  if (!groupId) return
  
  const group = fieldGroups.value.find((g: any) => g.group_id === groupId)
  if (!group || !group.items) return
  
  // 獲取該組下所有字段的 ID
  const newIds = group.items.map((f: any) => f.field_id)
  
  // 合併並去重
  const currentIds = new Set(props.modelValue as number[])
  const idsToAdd = newIds.filter((id: any) => !currentIds.has(id))
  
  if (idsToAdd.length === 0) {
    ElMessage.warning('該組中的字段已全部添加')
    selectedGroup.value = ''
    return
  }
  
  const finalIds = [...props.modelValue, ...idsToAdd]
  emit('update:modelValue', finalIds)
  
  ElMessage.success(`已添加 ${idsToAdd.length} 個字段`)
  selectedGroup.value = '' // 操作完成後重置選擇
}

onMounted(() => {
  fetchFieldGroups()
})

// 獲取字段類型的中文名
const getFieldTypeName = (type: string) => {
  const map: any = {
    text: '單行文本',
    textarea: '多行文本',
    number: '數字',
    select: '單選',
    multi_select: '多選',
    date: '日期',
    file: '附件',
    table: '表格'
  }
  return map[type] || type
}

// 獲取字段類型的 Tag 樣式
const getFieldTypeTag = (type: string) => {
  const map: any = {
    text: '',
    textarea: 'info',
    number: 'success',
    select: 'warning',
    multi_select: 'warning',
    date: 'danger',
    file: '',
    table: 'danger'
  }
  return map[type] || ''
}

// 計算屬性：已選字段對象列表 (根據 ID 從 allFields 中查找)
// 這裡我們需要維護一個本地的對象列表，以支持排序
const localTargetFields = ref([])

// 當 modelValue 或 allFields 變化時，更新 localTargetFields
watch([() => props.modelValue, () => props.allFields], () => {
  if (props.allFields.length === 0) return
  
  // 保持 modelValue 的順序
  const newTargets = []
  for (const id of props.modelValue) {
    const field = props.allFields.find((f: any) => f.field_id === id)
    if (field) {
      newTargets.push(field)
    }
  }
  localTargetFields.value = newTargets
}, { immediate: true })

// 計算屬性：待選字段列表 (排除已選的，並過濾搜索關鍵字)
const sourceFields = computed(() => {
  const selectedIds = new Set(props.modelValue as number[])
  return props.allFields.filter((f: any) => !selectedIds.has(f.field_id))
})

const filteredSourceFields = computed(() => {
  if (!sourceQuery.value) return sourceFields.value
  const q = sourceQuery.value.toLowerCase()
  return sourceFields.value.filter((f: any) => 
    f.field_name.toLowerCase().includes(q) || 
    getFieldTypeName(f.field_type).includes(q)
  )
})

// 添加單個字段
const add = (field: any) => {
  const newIds = [...props.modelValue, field.field_id]
  emit('update:modelValue', newIds)
}

// 添加搜索結果中的所有字段
const addAll = () => {
  const idsToAdd = filteredSourceFields.value.map((f: any) => f.field_id)
  const newIds = [...props.modelValue, ...idsToAdd]
  emit('update:modelValue', newIds)
}

// 移除單個字段
const remove = (field: any) => {
  const newIds = props.modelValue.filter((id: any) => id !== field.field_id)
  emit('update:modelValue', newIds)
}

// 清空所有已選
const removeAll = () => {
  emit('update:modelValue', [])
}

// 拖拽結束後，更新順序
const onDragEnd = () => {
  const newIds = localTargetFields.value.map((f: any) => f.field_id)
  emit('update:modelValue', newIds)
}
</script>

<style scoped>
.field-transfer {
  display: flex;
  align-items: center;
  gap: 10px;
  height: 500px;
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
  padding: 5px;
}

.field-item {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 8px 10px;
  margin-bottom: 5px;
  border-radius: 4px;
  cursor: pointer;
  transition: all 0.2s;
  border: 1px solid transparent;
}

.field-item:hover {
  background-color: #f5f7fa;
}

.source-item:hover {
  border-color: #dcdfe6;
}

.target-item {
  cursor: move;
  background-color: #f0f9eb;
  border-color: #e1f3d8;
}

.field-info {
  flex: 1;
  display: flex;
  flex-direction: column;
  margin-right: 10px;
  overflow: hidden;
}

.field-name {
  font-size: 14px;
  color: #303133;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.field-desc {
  font-size: 12px;
  color: #909399;
  margin-top: 2px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.action-icon {
  margin-left: 10px;
  color: #409eff;
  display: none;
}

.source-item:hover .action-icon {
  display: block;
}

.drag-handle {
  margin-right: 10px;
  cursor: move;
  color: #909399;
}

.remove-btn {
  margin-left: 10px;
  min-width: 24px;
  height: 24px;
}

.empty-text {
  text-align: center;
  color: #909399;
  margin-top: 50px;
  font-size: 13px;
}

.ghost {
  opacity: 0.5;
  background: #c8ebfb;
}

.draggable-list {
  min-height: 100%;
}
</style>