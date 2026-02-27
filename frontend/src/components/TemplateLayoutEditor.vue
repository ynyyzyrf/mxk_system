<template>
  <div class="layout-editor">
    <div class="editor-container">
      <!-- 左側：待選字段 -->
      <div class="pool-panel">
        <div class="panel-header">待分配字段</div>
        <div class="panel-body">
          <draggable 
            v-model="poolFields" 
            :group="{ name: 'fields', pull: true, put: true }"
            item-key="field_id"
            class="field-list"
            ghost-class="ghost"
          >
            <template #item="{ element }">
              <div class="field-item">
                <span class="field-name">{{ element.field_name }}</span>
                <el-tag size="small">{{ getFieldTypeName(element.field_type) }}</el-tag>
              </div>
            </template>
          </draggable>
          <div v-if="poolFields.length === 0" class="empty-text">已全部分配</div>
        </div>
      </div>

      <!-- 右側：分組管理 -->
      <div class="sections-panel">
        <div class="panel-header">
          <span>表單分組佈局</span>
          <el-button type="primary" link size="small" @click="addSection">
            <el-icon><Plus /></el-icon> 添加分組
          </el-button>
        </div>
        <div class="panel-body">
          <draggable 
            v-model="sections" 
            item-key="temp_id"
            handle=".section-drag-handle"
            class="section-list"
          >
            <template #item="{ element: section, index: sIndex }">
              <div class="section-item">
                <div class="section-header">
                  <div class="header-left">
                    <el-icon class="section-drag-handle"><Grid /></el-icon>
                    <el-button 
                      link 
                      size="small" 
                      @click="section.is_collapsed = !section.is_collapsed"
                      style="margin-right: 5px; padding: 0;"
                    >
                      <el-icon>
                        <ArrowRight v-if="section.is_collapsed" />
                        <ArrowDown v-else />
                      </el-icon>
                    </el-button>
                    <el-input 
                      v-model="section.section_name" 
                      placeholder="請輸入分組名稱" 
                      size="small"
                      style="width: 200px"
                    />
                    <el-tag size="small" type="info" style="margin-left: 10px">
                      {{ section.fields.length }} 字段
                    </el-tag>
                  </div>
                  <el-button type="danger" link size="small" @click="removeSection(sIndex)">
                    <el-icon><Delete /></el-icon>
                  </el-button>
                </div>
                <div class="section-content" v-show="!section.is_collapsed">
                  <draggable 
                    v-model="section.fields" 
                    :group="{ name: 'fields', pull: true, put: true }"
                    item-key="field_id"
                    class="section-field-list"
                    ghost-class="ghost"
                  >
                    <template #item="{ element: field, index: fIndex }">
                      <div class="field-item">
                        <span class="field-name">{{ field.field_name }}</span>
                        <div class="field-actions">
                          <el-checkbox v-model="field.is_required" :true-label="1" :false-label="0" size="small">必填</el-checkbox>
                          <el-button type="danger" link size="small" @click="removeFieldFromSection(sIndex, fIndex)">
                            <el-icon><Close /></el-icon>
                          </el-button>
                        </div>
                      </div>
                    </template>
                    <template #footer>
                      <div v-if="section.fields.length === 0" class="empty-drop-zone">拖拽字段到此處</div>
                    </template>
                  </draggable>
                </div>
              </div>
            </template>
          </draggable>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, watch, onMounted } from 'vue'
import draggable from 'vuedraggable'
import { Plus, Delete, Grid, Close, ArrowRight, ArrowDown } from '@element-plus/icons-vue'

const props = defineProps({
  // 所有已選字段（從 FieldTransfer 傳過來的原始數據）
  selectedFields: {
    type: Array,
    default: () => []
  },
  // 現有的分組配置（如果是編輯模式）
  initialSections: {
    type: Array,
    default: () => []
  },
  // 已經配置好的字段關聯（包含 section_id 信息）
  initialFieldsConfig: {
    type: Array,
    default: () => []
  }
})

const emit = defineEmits(['update:layout'])

// 數據結構定義
interface FieldItem {
  field_id: number
  field_name: string
  field_type: string
  is_required: number
  sort: number
  section_name?: string // 用於後端關聯
}

interface SectionItem {
  temp_id: number // 前端臨時ID，用於 key
  section_name: string
  sort: number
  fields: FieldItem[]
  is_collapsed?: boolean // 新增：是否折疊
}

const poolFields = ref<FieldItem[]>([])
const sections = ref<SectionItem[]>([])

// 初始化數據
const initData = () => {
  poolFields.value = []

  // 1. 構建現有分組
  if (props.initialSections && props.initialSections.length > 0) {
    sections.value = props.initialSections.map((s: any, index) => ({
      temp_id: Date.now() + index,
      section_name: s.section_name,
      sort: s.sort,
      fields: [],
      is_collapsed: false
    }))
  } else {
    // 默認創建一個「基礎信息」分組
    sections.value = [{
      temp_id: Date.now(),
      section_name: '基礎信息',
      sort: 0,
      fields: [],
      is_collapsed: false
    }]
  }

  // 2. 分配字段
  // 將 props.selectedFields 轉換為 FieldItem 格式
  const allFieldsMap = new Map()
  props.selectedFields.forEach((f: any) => {
    // 查找是否已有配置（例如必填屬性）
    const existingConfig = props.initialFieldsConfig.find((ic: any) => ic.field_id === f.field_id)
    allFieldsMap.set(f.field_id, {
      ...f,
      is_required: existingConfig ? existingConfig.is_required : 0,
      sort: 0
    })
  })

  // 遍歷 initialFieldsConfig，將已分配的字段放入對應分組
  const assignedFieldIds = new Set()
  
  if (props.initialFieldsConfig && props.initialFieldsConfig.length > 0) {
    // 這裡我們需要根據 section_id 找到對應的 section index
    // 但注意：initialSections 裡的順序和我們構建的 sections 順序是一致的
    // 我們可以建立 section_id -> section 對象的映射
    
    // 如果是新建模板，沒有 section_id，邏輯會不同。
    // 這裡假設是編輯模式，或者後端返回了完整的結構
    
    // 簡化邏輯：
    // 如果是編輯模式，我們應該依賴後端返回的 `section_id`
    // 但 `sections` 數組是我們剛才基於 `initialSections` 創建的，我們需要映射關係
    
    const sectionIdMap = new Map() // section_id -> section_index
    props.initialSections.forEach((s: any, index) => {
      sectionIdMap.set(s.section_id, index)
    })

    props.initialFieldsConfig.forEach((fc: any) => {
      const field = allFieldsMap.get(fc.field_id)
      if (field) {
        if (fc.section_id && sectionIdMap.has(fc.section_id)) {
          const sectionIndex = sectionIdMap.get(fc.section_id)
          sections.value[sectionIndex].fields.push(field)
          assignedFieldIds.add(field.field_id)
        }
        // 如果沒有 section_id，說明是未分配字段，稍後處理
      }
    })
  }

  // 3. 將未分配的字段放入 pool
  props.selectedFields.forEach((f: any) => {
    if (!assignedFieldIds.has(f.field_id)) {
      poolFields.value.push(allFieldsMap.get(f.field_id))
    }
  })
}

// 監聽 selectedFields 變化（例如用戶在上一步增刪了字段）
watch(() => props.selectedFields, () => {
  // 這裡需要做 diff，保留已有的佈局，只增刪變動的字段
  // 簡單起見，我們重新計算 pool，保留 sections 中的字段
  
  const newFieldIds = new Set(props.selectedFields.map((f: any) => f.field_id))
  
  // 1. 從 sections 中移除已刪除的字段
  sections.value.forEach(section => {
    section.fields = section.fields.filter(f => newFieldIds.has(f.field_id))
  })
  
  // 2. 從 pool 中移除已刪除的字段
  poolFields.value = poolFields.value.filter(f => newFieldIds.has(f.field_id))
  
  // 3. 添加新增加的字段到 pool
  const currentFieldIds = new Set()
  sections.value.forEach(s => s.fields.forEach(f => currentFieldIds.add(f.field_id)))
  poolFields.value.forEach(f => currentFieldIds.add(f.field_id))
  
  props.selectedFields.forEach((f: any) => {
    if (!currentFieldIds.has(f.field_id)) {
      poolFields.value.push({
        ...f,
        is_required: 0,
        sort: 0
      })
    }
  })
}, { deep: true })

// 監聽數據變化，向外發送更新
watch([sections, poolFields], () => {
  emitUpdate()
}, { deep: true })

const emitUpdate = () => {
  // 構建返回數據
  const resultSections = sections.value.map((s, index) => ({
    section_name: s.section_name,
    sort: index
  }))
  
  const resultFields: any[] = []
  
  // 處理分組中的字段
  sections.value.forEach((s, sIndex) => {
    s.fields.forEach((f, fIndex) => {
      resultFields.push({
        field_id: f.field_id,
        sort: fIndex,
        is_required: f.is_required,
        section_name: s.section_name // 關鍵：傳遞 section_name 供後端關聯
      })
    })
  })
  
  // 處理未分配的字段（如果業務允許未分配，可以放在這裡；如果不允許，這些字段將丟失或默認處理）
  // 建議：所有字段都應該被分配。如果有遺漏，可以自動歸入「其他」或報警。
  // 這裡我們將 poolFields 中的字段也加入，但不帶 section_name
  poolFields.value.forEach((f, index) => {
    resultFields.push({
      field_id: f.field_id,
      sort: resultFields.length + index, // 放到最後
      is_required: f.is_required
    })
  })

  emit('update:layout', {
    sections: resultSections,
    fields: resultFields
  })
}

const addSection = () => {
  sections.value.push({
    temp_id: Date.now(),
    section_name: `新分組 ${sections.value.length + 1}`,
    sort: sections.value.length,
    fields: [],
    is_collapsed: false
  })
}

const removeSection = (index: number) => {
  // 將該分組的字段移回 pool
  const fields = sections.value[index].fields
  poolFields.value.push(...fields)
  sections.value.splice(index, 1)
}

const removeFieldFromSection = (sIndex: number, fIndex: number) => {
  const field = sections.value[sIndex].fields[fIndex]
  sections.value[sIndex].fields.splice(fIndex, 1)
  poolFields.value.push(field)
}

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

onMounted(() => {
  initData()
  emitUpdate() // 初始化後立即觸發一次，確保數據格式正確
})
</script>

<style scoped>
.layout-editor {
  height: 500px;
  border: 1px solid #dcdfe6;
  border-radius: 4px;
}

.editor-container {
  display: flex;
  height: 100%;
}

.pool-panel {
  width: 250px;
  border-right: 1px solid #dcdfe6;
  display: flex;
  flex-direction: column;
  background-color: #f5f7fa;
}

.sections-panel {
  flex: 1;
  display: flex;
  flex-direction: column;
  background-color: #fff;
  overflow: hidden;
}

.panel-header {
  padding: 10px 15px;
  border-bottom: 1px solid #ebeef5;
  font-weight: bold;
  font-size: 14px;
  display: flex;
  justify-content: space-between;
  align-items: center;
  background-color: #fff;
}

.panel-body {
  flex: 1;
  overflow-y: auto;
  padding: 10px;
}

.field-list {
  min-height: 100%;
  padding-bottom: 20px;
}

.section-list {
  min-height: 100%;
}

.field-item {
  padding: 8px 10px;
  margin-bottom: 8px;
  background-color: #fff;
  border: 1px solid #dcdfe6;
  border-radius: 4px;
  cursor: move;
  display: flex;
  justify-content: space-between;
  align-items: center;
  transition: all 0.2s;
}

.field-item:hover {
  box-shadow: 0 2px 4px rgba(0, 0, 0, 0.1);
  border-color: #409eff;
}

.section-item {
  border: 1px solid #ebeef5;
  border-radius: 4px;
  margin-bottom: 15px;
  background-color: #fff;
}

.section-header {
  padding: 8px 12px;
  background-color: #f5f7fa;
  border-bottom: 1px solid #ebeef5;
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.header-left {
  display: flex;
  align-items: center;
  gap: 10px;
}

.section-drag-handle {
  cursor: move;
  color: #909399;
}

.section-content {
  padding: 10px;
  min-height: 60px;
}

.section-field-list {
  min-height: 140px;
  padding: 8px;
  border: 1px dashed #dcdfe6;
  border-radius: 4px;
}

.field-actions {
  display: flex;
  align-items: center;
  gap: 10px;
}

.empty-drop-zone {
  text-align: center;
  color: #909399;
  font-size: 12px;
  padding: 35px 0;
}

.empty-text {
  text-align: center;
  color: #909399;
  font-size: 12px;
  margin-top: 20px;
}

.ghost {
  opacity: 0.5;
  background: #c8ebfb;
}
</style>
