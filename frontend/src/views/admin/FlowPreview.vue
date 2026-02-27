<template>
  <div class="flow-preview-container">
    <div class="page-header">
      <el-button @click="$router.back()" circle><el-icon><ArrowLeft /></el-icon></el-button>
      <h2 class="title">畫布精準渲染預覽</h2>
    </div>

    <div class="canvas-wrapper">
      <VueFlow
        v-model:nodes="nodes"
        :edges="edges"
        :fit-view-on-init="true"
        :nodes-draggable="false"
        :nodes-connectable="false"
        :elements-selectable="false"
        :pan-on-drag="false"
        :zoom-on-scroll="false"
        :zoom-on-pinch="false"
        :zoom-on-double-click="false"
        @pane-ready="onPaneReady"
      >
        <Background />
        <Controls />
        
        <!-- 自定義節點模板 -->
        <template #node-brandNode="props">
          <div 
            class="brand-node" 
            :style="{ 
              width: props.data.w + 'px', 
              height: props.data.h + 'px',
              display: 'flex',
              flexDirection: 'column',
              alignItems: 'center',
              justifyContent: 'flex-start',
              padding: '15px',
              position: 'relative'
            }"
          >
            <div class="node-title" style="margin: 0 0 15px 0; font-size: 16px; font-weight: bold; text-align: center;">
              {{ props.data.title }}
            </div>

            <!-- 動態字段容器：確保字段渲染在節點內部 -->
            <div class="node-fields-container">
              <div 
                v-for="field in getFieldsByNodeId(props.id)" 
                :key="field.field_id"
                class="inner-field"
              >
                <span class="field-label">{{ field.field_name }}</span>
                <span class="field-value">{{ fillValues[field.field_id] || '未填寫' }}</span>
              </div>
            </div>
          </div>
        </template>
      </VueFlow>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, computed } from 'vue'
import { VueFlow, useVueFlow } from '@vue-flow/core'
import { Background } from '@vue-flow/background'
import { Controls } from '@vue-flow/controls'
import { ArrowLeft } from '@element-plus/icons-vue'

const { project } = useVueFlow()

// 1. 寫死流程圖數據
const nodes = ref([
  { 
    id: '1', 
    type: 'brandNode', 
    position: { x: 50, y: 50 }, 
    data: { 
      title: '市場定位', 
      w: 400, 
      h: 280
    } 
  },
  { id: '2', type: 'brandNode', position: { x: 500, y: 50 }, data: { title: '2 品牌對內表達', w: 200, h: 120 } },
  { id: '4', type: 'brandNode', position: { x: 500, y: 250 }, data: { title: '4 解決方案', w: 200, h: 120 } }
])
const edges = ref([])

// 2. 字段配置 (全體強制掛靠在市場定位節點)
const fields = ref([
  { field_id: 1, field_name: '①賽道', attach_node_id: '1', offset_x: 20, offset_y: 60 },
  { field_id: 2, field_name: '②A人群:地區+數字+群體', attach_node_id: '1', offset_x: 20, offset_y: 120 },
  { field_id: 3, field_name: '③B人群:地區+數字+群體(例:美國地區400萬餐企)', attach_node_id: '1', offset_x: 20, offset_y: 180 }
])

// 用戶填寫的數據 (響應式)
const fillValues = ref<Record<number, string>>({
  1: '',
  2: '',
  3: ''
})

// 獲取掛靠在特定節點上的字段
const getFieldsByNodeId = (nodeId: string) => {
  return fields.value.filter(f => f.attach_node_id === nodeId)
}

const onPaneReady = (instance: any) => {
  instance.fitView()
}

onMounted(() => {
  const savedData = localStorage.getItem('mock_fill_data')
  const savedConfig = localStorage.getItem('mock_field_config')
  if (savedData) fillValues.value = JSON.parse(savedData)
  if (savedConfig) fields.value = JSON.parse(savedConfig)
})
</script>

<style scoped>
.flow-preview-container {
  display: flex;
  flex-direction: column;
  height: calc(100vh - 100px);
  background: #f9fafb;
}
.page-header {
  padding: 15px;
  display: flex;
  align-items: center;
  gap: 15px;
  background: #fff;
  border-bottom: 1px solid #e5e7eb;
}
.title { margin: 0; font-size: 18px; }
.canvas-wrapper {
  flex: 1;
  position: relative; /* 關鍵：為字段渲染提供基準 */
  overflow: hidden;
}

/* 字段渲染樣式 */
.node-fields-container {
  width: 100%;
  display: flex;
  flex-direction: column;
  gap: 10px;
  margin-top: 10px;
}

.inner-field {
  padding: 8px 12px;
  background: #f9fafb;
  border: 1px solid #e5e7eb;
  border-radius: 6px;
  font-size: 12px;
  color: #333;
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  text-align: left;
  box-shadow: 0 1px 2px rgba(0,0,0,0.02);
}

.field-label { 
  font-weight: bold; 
  color: #666; 
  margin-bottom: 4px;
  font-size: 11px;
  white-space: normal;
  word-break: break-all;
  line-height: 1.4;
  width: 100%;
}

.field-value { 
  color: #111; 
  line-height: 1.4;
}

/* 流程圖節點樣式 */
.brand-node {
  background: #ffffff;
  border: 1px solid #9ca3af;
  border-radius: 8px;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 10px;
  box-sizing: border-box;
}

/* 市場定位節點專用樣式 */
.market-node {
  justify-content: flex-start; /* 標題置頂 */
}

.node-title { 
  font-weight: bold; 
  font-size: 16px;
  margin-bottom: 15px;
  width: 100%;
  text-align: center;
}

.node-content {
  width: 100%;
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.content-item {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  font-size: 12px;
  line-height: 1.4;
  border-left: 2px solid #e5e7eb;
  padding-left: 8px;
}

.item-label {
  font-weight: bold;
  color: #666;
  margin-bottom: 2px;
}

.item-value {
  color: #333;
}
</style>
