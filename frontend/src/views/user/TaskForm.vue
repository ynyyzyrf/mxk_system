<template>
  <div class="task-form">
    <el-card v-if="task">
      <template #header>
        <div class="card-header">
          <div class="header-left">
            <el-button @click="$router.back()" circle size="small">
              <el-icon><ArrowLeft /></el-icon>
            </el-button>
            <span class="task-title">{{ task.task_name }}</span>
          </div>
          <div class="header-actions">
            <el-button @click="handleSave(0)">暫存</el-button>
            <el-button type="primary" @click="handleSave(1)">提交</el-button>
            <el-button type="success" @click="handlePreview">預覽模型</el-button>
          </div>
        </div>
      </template>
      
      <!-- 頂部圖片參考字段 -->
      <div v-if="task?.task_image" class="reference-field">
        <el-form-item label="任務參考圖">
          <div class="image-preview-wrapper">
            <el-image 
              :src="task.task_image" 
              :preview-src-list="[task.task_image]"
              :initial-index="0"
              preview-teleported
              fit="cover"
              class="field-thumbnail"
            />
            <div class="preview-overlay">
              <el-icon><ZoomIn /></el-icon>
              <span>點擊查看大圖 (支持縮放)</span>
            </div>
          </div>
        </el-form-item>
      </div>

      <el-form :model="formData" label-width="120px" label-position="top">
        
        <!-- 分組顯示邏輯 -->
        <div v-if="task?.template?.sections && task.template.sections.length > 0">
          <el-collapse v-model="activeSections">
            <el-collapse-item 
              v-for="section in sortedSections" 
              :key="section.section_id" 
              :name="section.section_id"
            >
              <template #title>
                <div class="section-title">{{ section.section_name }}</div>
              </template>
              
              <el-row :gutter="20">
                <el-col v-for="tf in getFieldsBySection(section.section_id)" :key="tf.field_id" :span="12">
                  <el-form-item 
                    :label="tf.field.field_name" 
                    :required="tf.is_required === 1"
                    :title="tf.field.field_desc"
                  >
                    <!-- 動態渲染組件 (復用) -->
                    <component :is="getFieldComponent(tf)" :tf="tf" />
                  </el-form-item>
                </el-col>
              </el-row>
            </el-collapse-item>
            
            <!-- 默認分組（未分配字段） -->
            <el-collapse-item v-if="getFieldsBySection(null).length > 0" name="default" title="其他信息">
              <el-row :gutter="20">
                <el-col v-for="tf in getFieldsBySection(null)" :key="tf.field_id" :span="12">
                   <el-form-item 
                    :label="tf.field.field_name" 
                    :required="tf.is_required === 1"
                    :title="tf.field.field_desc"
                  >
                    <component :is="getFieldComponent(tf)" :tf="tf" />
                  </el-form-item>
                </el-col>
              </el-row>
            </el-collapse-item>
          </el-collapse>
        </div>

        <!-- 傳統平鋪顯示 (如果沒有分組) -->
        <el-row :gutter="20" v-else>
          <el-col :span="24">
            <el-row :gutter="20">
              <el-col v-for="tf in task.template.fields" :key="tf.field_id" :span="12">
                <el-form-item 
                  :label="tf.field.field_name" 
                  :required="tf.is_required === 1"
                  :title="tf.field.field_desc"
                >
                  <component :is="getFieldComponent(tf)" :tf="tf" />
                </el-form-item>
              </el-col>
            </el-row>
          </el-col>
        </el-row>
      </el-form>
    </el-card>

    <!-- 模型預覽對話框 -->
    <el-dialog v-model="previewVisible" title="模型預覽" width="80%">
      <div v-if="previewData" class="preview-content">
        <h4>{{ previewData.template_name }}</h4>
        <div class="model-box">
          <!-- 這裏根據 model_type 渲染不同的預覽組件 -->
          <pre>{{ JSON.stringify(JSON.parse(previewData.filled_data), null, 2) }}</pre>
          <div v-if="previewData.model_type === 0" class="hardcoded-model">
            <p>這是一個寫死模型的模擬展示...</p>
          </div>
        </div>
      </div>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, computed, watch, h, resolveComponent } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ArrowLeft, Picture, ZoomIn, Delete, Plus } from '@element-plus/icons-vue'
import axios from 'axios'
import { ElMessage, ElInput, ElInputNumber, ElSelect, ElOption, ElDatePicker, ElTable, ElTableColumn, ElButton, ElIcon } from 'element-plus'

const route = useRoute()
const router = useRouter()
const task = ref<any>(null)
const formData = ref<any>({})
const previewVisible = ref(false)
const previewData = ref<any>(null)
const showFullImage = ref(false)
const activeSections = ref<any[]>([]) // 當前展開的分組

const isCanvasModel = computed(() => task.value?.template?.model_type === 2)

// 分組排序
const sortedSections = computed(() => {
  if (!task.value?.template?.sections) return []
  return [...task.value.template.sections].sort((a, b) => a.sort - b.sort)
})

// 根據 section_id 獲取字段
const getFieldsBySection = (sectionId: number | null) => {
  if (!task.value?.template?.fields) return []
  return task.value.template.fields
    .filter((tf: any) => tf.section_id === sectionId)
    .sort((a: any, b: any) => a.sort - b.sort)
}

const parseOptions = (opts: any) => {
  if (!opts) return []
  if (Array.isArray(opts)) return opts
  try {
    const parsed = typeof opts === 'string' ? JSON.parse(opts) : opts
    return Array.isArray(parsed) ? parsed : []
  } catch (e) {
    console.error('解析選項失敗:', e, opts)
    return []
  }
}

// 動態渲染字段組件函數
const getFieldComponent = (tf: any) => {
  const type = tf.field.field_type
  
  if (['text', 'textarea'].includes(type)) {
    return h(ElInput, {
      modelValue: formData.value[tf.field_id],
      'onUpdate:modelValue': (val: any) => { formData.value[tf.field_id] = val; saveToLocal() },
      type: type,
      placeholder: tf.field.field_desc
    })
  } else if (type === 'number') {
    return h(ElInputNumber, {
      modelValue: formData.value[tf.field_id],
      'onUpdate:modelValue': (val: any) => { formData.value[tf.field_id] = val; saveToLocal() },
      style: { width: '100%' }
    })
  } else if (['select', 'multi_select'].includes(type)) {
    return h(ElSelect, {
      modelValue: formData.value[tf.field_id],
      'onUpdate:modelValue': (val: any) => { formData.value[tf.field_id] = val; saveToLocal() },
      multiple: type === 'multi_select',
      style: { width: '100%' }
    }, {
      default: () => parseOptions(tf.field.field_options).map((opt: any) => 
        h(ElOption, { key: opt, label: opt, value: opt })
      )
    })
  } else if (type === 'date') {
    return h(ElDatePicker, {
      modelValue: formData.value[tf.field_id],
      'onUpdate:modelValue': (val: any) => { formData.value[tf.field_id] = val; saveToLocal() },
      type: 'date',
      style: { width: '100%' }
    })
  } else if (type === 'table') {
    // 表格組件比較複雜，使用渲染函數構建
    return h('div', { class: 'table-field-container' }, [
      h(ElTable, {
        data: formData.value[tf.field_id] || [],
        border: true,
        style: { width: '100%' }
      }, {
        default: () => [
          ...parseOptions(tf.field.field_options).map((col: any) => 
            h(ElTableColumn, { key: col.label, label: col.label }, {
              default: (scope: any) => h(ElInput, {
                modelValue: scope.row[col.label],
                'onUpdate:modelValue': (val: any) => { scope.row[col.label] = val; saveToLocal() },
                placeholder: col.placeholder
              })
            })
          ),
          h(ElTableColumn, { label: '操作', width: 80, align: 'center' }, {
            default: (scope: any) => h(ElButton, {
              link: true,
              type: 'danger',
              onClick: () => removeTableRow(tf.field_id, scope.$index)
            }, {
              default: () => h(ElIcon, null, { default: () => h(Delete) })
            })
          })
        ]
      }),
      h(ElButton, {
        type: 'primary',
        link: true,
        style: { marginTop: '8px' },
        onClick: () => addTableRow(tf.field_id, tf.field.field_options)
      }, {
        default: () => [h(ElIcon, null, { default: () => h(Plus) }), ' 填寫人可新增行']
      })
    ])
  }
  
  return h('div', `不支持的類型: ${type}`)
}

const fetchTask = async () => {
  try {
    const res = await axios.get(`/api/user/task/detail/${route.params.id}`, {
      headers: { Authorization: `Bearer ${localStorage.getItem('token')}` }
    })
    task.value = res.data
    
    // 初始化 formData 默認值
    res.data.template.fields.forEach((tf: any) => {
      if (tf.field.field_type === 'table') {
        formData.value[tf.field_id] = []
      } else {
        formData.value[tf.field_id] = ''
      }
    })
    
    // 默認展開所有分組
    if (res.data.template.sections) {
      activeSections.value = [...res.data.template.sections.map((s: any) => s.section_id), 'default']
    }

    // 如果已有填充數據，則加載
    if (res.data.form_data && res.data.form_data.form_data) {
      try {
        const savedData = JSON.parse(res.data.form_data.form_data)
        Object.assign(formData.value, savedData)
      } catch (e) {
        console.error('解析已保存數據失敗:', e)
      }
    }
  } catch (error) {
    ElMessage.error('獲取任務詳情失敗')
  }
}

const addTableRow = (fieldId: number, colOptions: any) => {
  if (!formData.value[fieldId]) {
    formData.value[fieldId] = []
  }
  
  const columns = parseOptions(colOptions)
  const newRow: any = {}
  columns.forEach((col: any) => {
    newRow[col.label] = ''
  })
  
  formData.value[fieldId].push(newRow)
  saveToLocal()
}

const removeTableRow = (fieldId: number, index: number) => {
  if (formData.value[fieldId]) {
    formData.value[fieldId].splice(index, 1)
    saveToLocal()
  }
}

// 保存數據到本地 localStorage 以供預覽頁面使用
const saveToLocal = () => {
  localStorage.setItem('mock_fill_data', JSON.stringify(formData.value))
}

// XML 轉義函數
const escapeXml = (unsafe: string) => {
  if (typeof unsafe !== 'string') return String(unsafe)
  return unsafe.replace(/[<>&"']/g, (c) => {
    switch (c) {
      case '<': return '&lt;';
      case '>': return '&gt;';
      case '&': return '&amp;';
      case '"': return '&quot;';
      case "'": return '&apos;';
      default: return c;
    }
  })
}

const handleSave = async (status: number) => {
  try {
    await axios.post('/api/user/form/save', {
      task_id: parseInt(route.params.id as string),
      form_data: JSON.stringify(formData.value),
      status: status
    }, {
      headers: { Authorization: `Bearer ${localStorage.getItem('token')}` }
    })
    if (status !== 1) {
      ElMessage.success('暫存成功')
    }
    if (status === 1) {
      localStorage.setItem('mock_fill_data', JSON.stringify(formData.value))
      router.push({ path: `/app/task/${route.params.id}/preview`, query: { autosave: '1', returnTo: '/app/tasks' } })
    }
  } catch (error) {
    ElMessage.error('操作失敗')
  }
}

const handlePreview = () => {
  // 保存當前填寫數據到本地
  localStorage.setItem('mock_fill_data', JSON.stringify(formData.value))
  router.push(`/app/task/${task.value.task_id}/preview`)
}

onMounted(() => {
  fetchTask()
})
</script>

<style scoped>
.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}
.header-left {
  display: flex;
  align-items: center;
  gap: 12px;
}
.task-title {
  font-weight: bold;
  font-size: 16px;
}
.preview-content {
  text-align: center;
}
.model-box {
  border: 1px solid #dcdfe6;
  padding: 20px;
  background-color: #fff;
  min-height: 300px;
}

.realtime-preview-container {
  border: 1px solid #dcdfe6;
  border-radius: 4px;
  background: #fff;
  overflow: hidden;
}

.preview-header {
  padding: 10px 15px;
  background: #f5f7fa;
  border-bottom: 1px solid #dcdfe6;
  display: flex;
  justify-content: space-between;
  align-items: center;
  font-weight: bold;
}

.iframe-wrapper {
  padding: 0;
  background: #fff;
}

.reference-field {
  margin-bottom: 20px;
  padding: 0 10px;
}

.image-preview-wrapper {
  position: relative;
  width: 120px;
  height: 120px;
  border: 1px solid #dcdfe6;
  border-radius: 4px;
  cursor: pointer;
  overflow: hidden;
}

.field-thumbnail {
  width: 100%;
  height: 100%;
  transition: all 0.3s;
}

.preview-overlay {
  position: absolute;
  top: 0;
  left: 0;
  width: 100%;
  height: 100%;
  background: rgba(0, 0, 0, 0.5);
  color: #fff;
  display: flex;
  flex-direction: column;
  justify-content: center;
  align-items: center;
  opacity: 0;
  transition: opacity 0.3s;
  font-size: 12px;
  gap: 4px;
  pointer-events: none; /* 確保點擊事件能穿透到下方的 el-image */
}

.image-preview-wrapper:hover .preview-overlay {
  opacity: 1;
}

.image-preview-wrapper:hover .field-thumbnail {
  transform: scale(1.1);
}

.full-image-container {
  max-height: 70vh;
  overflow-y: auto;
  display: flex;
  justify-content: center;
}

.table-field-container {
  width: 100%;
  margin-top: 10px;
}

:deep(.el-table .cell) {
  padding: 5px;
}
</style>
