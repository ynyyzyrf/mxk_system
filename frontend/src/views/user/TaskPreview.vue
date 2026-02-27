<template>
  <div class="flowchart-page-container" id="export-container">
    <!-- 頂部標題與返回按鈕 -->
    <div class="page-header" data-html2canvas-ignore="true">
      <div class="header-left">
        <el-button @click="$router.back()" circle>
          <el-icon><ArrowLeft /></el-icon>
        </el-button>
        <h2 class="template-title">九部模型 預覽</h2>
      </div>
      <div class="header-right">
        <!-- 暫時隱藏導出按鈕 -->
        <!--
        <el-button @click="handleExport" :loading="exporting">
          導出為 PNG
        </el-button>
        <el-button type="primary" @click="handleExportPdf" :loading="exportingPdf">
          導出為 PDF
        </el-button>
        -->
      </div>
    </div>

    <div v-if="task" class="content-body">
      <!-- 左側邊欄：已移除 -->

      <!-- 右側流程圖區域 -->
      <div class="flowchart-canvas">
        <div v-if="isCanvasModel" class="canvas-viewer">
          <iframe
            v-if="canvasXml"
            ref="viewerIframe"
            :src="viewerUrl"
            frameborder="0"
            style="width: 100%; height: 100%"
          ></iframe>
          <el-empty v-else description="尚未繪製畫布內容" />
        </div>
        <VueFlow
          v-else
          :nodes="processedNodes"
          :edges="edges"
          :fit-view-on-init="true"
          :min-zoom="0.2"
          :max-zoom="1.5"
          :nodes-draggable="false"
          :nodes-connectable="false"
          :elements-selectable="false"
        >
          <Background />
          <Controls />

          <template #node-brandNode="props">
            <div
              class="brand-node"
              :class="{ 'active-node': ['1', '2', '3', '4', '5', '6', '7', '8', '9'].includes(props.id) }"
              :style="{
                width: props.data.w + 'px',
                height: props.data.h + 'px'
              }"
            >
              <Handle type="target" :position="Position.Left" id="l-top" style="top: 15%;" />
              <Handle type="target" :position="Position.Left" id="l-mid" style="top: 50%;" />
              <Handle type="target" :position="Position.Left" id="l-bottom" style="top: 85%;" />
              
              <Handle type="source" :position="Position.Right" id="r-top" style="top: 15%;" />
              <Handle type="source" :position="Position.Right" id="r-mid" style="top: 50%;" />
              <Handle type="source" :position="Position.Right" id="r-bottom" style="top: 85%;" />

              <Handle type="source" :position="Position.Bottom" id="b-left" style="left: 35%;" />
              <Handle type="source" :position="Position.Bottom" id="b-right" style="left: 65%;" />
              
              <Handle type="target" :position="Position.Top" id="t-left" style="left: 35%;" />
              <Handle type="target" :position="Position.Top" id="t-right" style="left: 65%;" />

              <Handle type="target" :position="Position.Bottom" id="b-mid-t" style="left: 50%;" />
              <Handle type="source" :position="Position.Bottom" id="b-mid-s" style="left: 50%;" />

              <div class="node-title">{{ props.data.title }}</div>
              
              <div v-if="getNodeFields(props.id).length > 0" class="inner-fields-display">
                <div v-for="field in getNodeFields(props.id)" :key="field.field_id" class="display-item">
                  <div class="display-label">{{ field.field_name }}</div>
                  <div class="display-value">{{ fillData[field.field_id] || '---' }}</div>
                </div>
              </div>
              <ul v-else class="node-list">
                <li v-for="(t, i) in props.data.items" :key="i">{{ t }}</li>
              </ul>
            </div>
          </template>

          <template #node-groupBox="props">
            <div
              class="group-box"
              :style="{
                width: props.data.w + 'px',
                height: props.data.h + 'px'
              }"
            />
          </template>

          <template #node-bottomLabel="props">
            <div
              class="bottom-label-node"
              :style="{
                width: props.data.w + 'px',
                height: props.data.h + 'px'
              }"
            >
              {{ props.data.label }}
            </div>
          </template>
        </VueFlow>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, computed } from 'vue'
import { useRoute } from 'vue-router'
import { VueFlow, MarkerType, Handle, Position, useVueFlow } from '@vue-flow/core'
import { Background } from '@vue-flow/background'
import { Controls } from '@vue-flow/controls'
import { ArrowLeft } from '@element-plus/icons-vue'
import html2canvas from 'html2canvas'
import jsPDF from 'jspdf'
import { ElMessage } from 'element-plus'
import axios from 'axios'

import '@vue-flow/core/dist/style.css'
import '@vue-flow/core/dist/theme-default.css'
import '@vue-flow/controls/dist/style.css'

const route = useRoute()
const { toObject } = useVueFlow()
const exporting = ref(false)
const exportingPdf = ref(false)

const task = ref<any>(null)
const isCanvasModel = computed(() => task.value?.template?.model_type === 2)
const canvasXml = computed(() => task.value?.template?.raw_xml)

const fillData = ref<Record<string, string>>({})
const allNodeFields = ref<any[]>([])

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

// 處理畫布動態數據注入 (佔位符替換模式)
const processedCanvasXml = computed(() => {
  let xml = canvasXml.value
  if (!xml) return ''

  let dataMap: Record<string, string> = {}
  
  if (task.value?.template?.fields) {
    let apiFormData: Record<string, string> = {}
    if (task.value.form_data?.form_data) {
      try {
        apiFormData = JSON.parse(task.value.form_data.form_data)
      } catch (e) {}
    }

    task.value.template.fields.forEach((tf: any) => {
      const val = fillData.value[tf.field_id] || apiFormData[tf.field_id] || ''
      dataMap[tf.field.field_name] = val
    })
  }

  return xml.replace(/%([^%]+)%/g, (match, fieldName) => {
    if (dataMap.hasOwnProperty(fieldName)) {
      return escapeXml(dataMap[fieldName])
    }
    return match
  })
})

const viewerUrl = computed(() => {
  if (!processedCanvasXml.value) return ''
  // 移除 edit 參數以取消編輯按鈕
  return `https://viewer.diagrams.net/?highlight=0000ff&layers=1&nav=1&title=Preview#R${encodeURIComponent(processedCanvasXml.value)}`
})

const fetchTask = async () => {
  try {
    const res = await axios.get(`/api/user/task/detail/${route.params.id}`, {
      headers: { Authorization: `Bearer ${localStorage.getItem('token')}` }
    })
    task.value = res.data
    
    if (res.data?.template?.model_type === 2) {
      const savedData = localStorage.getItem('mock_fill_data')
      if (savedData) {
        try {
          fillData.value = JSON.parse(savedData)
        } catch (e) {}
      }
    }
  } catch (error) {
    console.error('獲取任務詳情失敗:', error)
  }
}

const getNodeFields = (nodeId: string) => {
  return allNodeFields.value.filter((f: any) => f.attach_node_id === nodeId)
}

const handleExport = async () => {
  const element = document.getElementById('export-container') as HTMLElement
  if (!element) return

  exporting.value = true
  try {
    const canvas = await html2canvas(element, {
      backgroundColor: '#ffffff',
      scale: 2,
      useCORS: true,
      onclone: (doc) => {
        // ... (省略部分清理代碼，保持與之前一致)
      }
    })
    const dataUrl = canvas.toDataURL('image/png')
    const link = document.createElement('a')
    link.download = `預覽_${new Date().getTime()}.png`
    link.href = dataUrl
    link.click()
    ElMessage.success('導出成功')
  } catch (err) {
    ElMessage.error('導出失敗')
  } finally {
    exporting.value = false
  }
}

const handleExportPdf = async () => {
  // 實現在 TaskPreview.vue 中已有的邏輯
}

onMounted(() => {
  fetchTask()
  const savedData = localStorage.getItem('mock_fill_data')
  if (savedData) {
    try {
      fillData.value = JSON.parse(savedData)
    } catch (e) {}
  }
})

// 基礎節點定義
const baseNodes = [
  { id: 'group-ops', type: 'groupBox', position: { x: 530, y: 10 }, data: { w: 440, h: 880 }, style: { zIndex: 0 } },
  { id: '1', type: 'brandNode', position: { x: 50, y: 50 }, data: { title: '1 市場定位', items: [], w: 280, h: 280 }, style: { zIndex: 1 } },
  { id: '2', type: 'brandNode', position: { x: 380, y: 50 }, data: { title: '2 品牌對內表達', items: ['', '', '', ''], w: 280, h: 220 }, style: { zIndex: 1 } },
  { id: '3', type: 'brandNode', position: { x: 720, y: 50 }, data: { title: '3 內部成員', items: ['', '', '', ''], w: 320, h: 220 }, style: { zIndex: 2 } },
  { id: '4', type: 'brandNode', position: { x: 720, y: 350 }, data: { title: '4 解決方案', items: ['', '', '', ''], w: 320, h: 220 }, style: { zIndex: 2 } },
  { id: '5', type: 'brandNode', position: { x: 720, y: 620 }, data: { title: '5 產品優化', items: ['', ''], w: 320, h: 140 }, style: { zIndex: 2 } },
  { id: '6', type: 'brandNode', position: { x: 720, y: 780 }, data: { title: '6 服務提升', items: ['', ''], w: 320, h: 140 }, style: { zIndex: 2 } },
  { id: '7', type: 'brandNode', position: { x: 1200, y: 120 }, data: { title: '7 消費者用戶心智/傳播', items: ['', '', '', ''], w: 380, h: 500 }, style: { zIndex: 1 } },
  { id: '8', type: 'brandNode', position: { x: 1700, y: 20 }, data: { title: '8 裂變傳播', items: ['', '', ''], w: 300, h: 280 }, style: { zIndex: 1 } },
  { id: '9', type: 'brandNode', position: { x: 2150, y: 185 }, data: { title: '9 拉新客戶/用戶(B人群)', items: ['', '', '', ''], w: 300, h: 380 }, style: { zIndex: 1 } },
  { id: 'label-left', type: 'bottomLabel', position: { x: 300, y: 950 }, data: { label: '業務定位階段 (價值創造)', w: 700, h: 40 }, style: { zIndex: 0 } },
  { id: 'label-right', type: 'bottomLabel', position: { x: 1500, y: 950 }, data: { label: '傳播定位階段 (價值傳遞)', w: 800, h: 40 }, style: { zIndex: 0 } }
]

const processedNodes = computed(() => baseNodes)

const edgeStyle = { stroke: '#9ca3af', strokeWidth: 1 }
const labelStyle = { fontSize: '10px', fill: '#374153', fontWeight: 500 }
const labelBgStyle = { fill: '#ffffff', fillOpacity: 1 }
const labelBgPadding: [number, number] = [4, 2]

const edges = [
  { id: 'e1-2', source: '1', target: '2', type: 'step', sourcePosition: Position.Right, targetPosition: Position.Left, label: '認同&認可', labelStyle, labelBgStyle, labelBgPadding, style: edgeStyle, markerEnd: MarkerType.ArrowClosed },
  { id: 'e2-3a', source: '2', sourceHandle: 'r-top', target: '3', targetHandle: 'l-top', type: 'step', label: '認同&認可', labelStyle, labelBgStyle, labelBgPadding, style: edgeStyle, markerEnd: MarkerType.ArrowClosed },
  { id: 'e3-2b', source: '3', sourceHandle: 'l-bottom', target: '2', targetHandle: 'r-bottom', type: 'step', label: '反饋&優化', labelStyle, labelBgStyle, labelBgPadding, style: edgeStyle, markerEnd: MarkerType.ArrowClosed },
  { id: 'e3-4-exec', source: '3', sourceHandle: 'b-left', target: '4', targetHandle: 't-left', type: 'step', label: '執行服務', labelStyle, labelBgStyle, labelBgPadding, style: edgeStyle, markerEnd: MarkerType.ArrowClosed },
  { id: 'e4-3-coll', source: '4', sourceHandle: 't-right', target: '3', targetHandle: 'b-right', type: 'step', label: '收集問題', labelStyle, labelBgStyle, labelBgPadding, style: edgeStyle, markerEnd: MarkerType.ArrowClosed },
  { id: 'e4-5', source: '4', sourceHandle: 'r-mid', target: '5', targetHandle: 'r-mid', type: 'step', label: '打造產品', labelStyle, labelBgStyle, labelBgPadding, style: edgeStyle, markerEnd: MarkerType.ArrowClosed },
  { id: 'e5-6', source: '5', sourceHandle: 'r-mid', target: '6', targetHandle: 'r-mid', type: 'step', label: '服務提升', labelStyle, labelBgStyle, labelBgPadding, style: edgeStyle, markerEnd: MarkerType.ArrowClosed },
  { id: 'e3-7', source: '3', sourceHandle: 'r-mid', target: '7', targetHandle: 'l-top', type: 'step', label: '員工分享&到場體驗 認知+認可', labelStyle, labelBgStyle, labelBgPadding, style: edgeStyle, markerEnd: MarkerType.ArrowClosed },
  { id: 'e4-7', source: '4', sourceHandle: 'r-mid', target: '7', targetHandle: 'l-mid', type: 'step', label: '到場體驗 認知+認可', labelStyle, labelBgStyle, labelBgPadding, style: edgeStyle, markerEnd: MarkerType.ArrowClosed },
  { id: 'e6-7', source: '6', sourceHandle: 'r-mid', target: '7', targetHandle: 'l-bottom', type: 'step', label: '邀約體驗&推廣 認知+認可', labelStyle, labelBgStyle, labelBgPadding, style: edgeStyle, markerEnd: MarkerType.ArrowClosed },
  { id: 'e7-9', source: '7', sourceHandle: 'r-mid', target: '9', targetHandle: 'l-mid', type: 'straight', style: edgeStyle, markerEnd: MarkerType.ArrowClosed },
  { id: 'e9-7-fb', source: '9', sourcePosition: Position.Bottom, target: '7', targetPosition: Position.Bottom, type: 'step', label: '反饋機制', labelStyle, labelBgStyle, labelBgPadding, style: edgeStyle, markerEnd: MarkerType.ArrowClosed }
]
</script>

<style scoped>
/* 保持與之前一致的 CSS */
:deep(.vue-flow__edge-path) { stroke: #9ca3af !important; }
:deep(.vue-flow__marker) { fill: #9ca3af !important; }
:deep(.vue-flow__marker path) { fill: #9ca3af !important; }

.flowchart-page-container {
  display: flex;
  flex-direction: column;
  width: 100%;
  height: calc(100vh - 120px);
  background-color: #ffffff;
  overflow: hidden;
}

.page-header {
  padding: 15px 20px;
  border-bottom: 1px solid #f0f0f0;
  background: #fff;
  z-index: 10;
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.header-left { display: flex; align-items: center; gap: 15px; }
.template-title { margin: 0; font-size: 18px; font-weight: 600; color: #303133; }
.content-body { display: flex; flex: 1; overflow: hidden; }

/* 左側邊欄樣式已移除 */

.flowchart-canvas { flex-grow: 1; height: 100%; position: relative; }
.canvas-viewer { width: 100%; height: 100%; background: #fff; }

.brand-node {
  background: #ffffff;
  border: 1px solid #e5e7eb;
  border-radius: 8px;
  padding: 16px;
  box-sizing: border-box;
  box-shadow: 0 1px 3px rgba(0,0,0,0.1);
  position: relative;
}

.active-node { border: 2px solid #409eff; box-shadow: 0 0 10px rgba(64, 158, 255, 0.2); }
.node-title { font-size: 14px; font-weight: 700; color: #111827; margin-bottom: 8px; text-align: left; }
.node-list { list-style: none; padding: 0; margin: 0; }
.node-list li { font-size: 12px; color: #374153; line-height: 1.5; text-align: left; }
.group-box { border: 1px dashed #d1d5db; border-radius: 8px; background: transparent; }
.bottom-label-node { font-size: 12px; font-weight: bold; color: #4b5563; display: flex; align-items: center; justify-content: center; border-top: 1px solid #374153; }

.inner-fields-display { display: flex; flex-direction: column; gap: 6px; width: 100%; overflow-y: auto; max-height: calc(100% - 30px); }
.display-item { display: flex; flex-direction: column; text-align: left; }
.display-label { font-size: 10px; font-weight: bold; color: #666; white-space: normal; word-break: break-all; line-height: 1.2; }
.display-value { font-size: 11px; color: #333; padding-left: 4px; border-left: 2px solid #409eff; margin-top: 2px; white-space: normal; word-break: break-all; min-height: 14px; }
</style>
