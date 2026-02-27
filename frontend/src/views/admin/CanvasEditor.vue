<template>
  <div class="canvas-editor-container">
    <div class="editor-header">
      <div class="header-left">
        <el-button @click="goBack" :icon="ArrowLeft">返回</el-button>
        <span class="template-name">{{ template?.template_name }} - 畫布設計</span>
      </div>
      <div class="header-right">
        <el-tag v-if="saving" type="info">正在保存...</el-tag>
        <el-button type="primary" @click="saveAndExit" :loading="saving">保存並退出</el-button>
      </div>
    </div>
    
    <div class="iframe-wrapper">
      <iframe
        ref="drawioIframe"
        id="drawio-iframe"
        :src="drawIoUrl"
        frameborder="0"
        @load="onIframeLoad"
      ></iframe>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, onBeforeUnmount } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ArrowLeft } from '@element-plus/icons-vue'
import axios from 'axios'
import { ElMessage } from 'element-plus'

const route = useRoute()
const router = useRouter()
const templateId = route.params.id
const template = ref<any>(null)
const saving = ref(false)
const drawioIframe = ref<HTMLIFrameElement | null>(null)

// draw.io embed URL
// embed=1: embed mode
// ui=min: minimal UI
// spin=1: show loading spinner
// proto=json: use JSON protocol for messages
// saveAndExit=1: show save and exit buttons
// noSaveBtn=1: hide default save button (we use our own)
const drawIoUrl = 'https://embed.diagrams.net/?embed=1&ui=min&spin=1&proto=json&configure=1'

const fetchTemplate = async () => {
  if (!templateId) {
    ElMessage.error('無效的模板 ID')
    return
  }
  try {
    console.log('Fetching template details for ID:', templateId)
    const res = await axios.get(`/api/admin/template/${templateId}`, {
      headers: { Authorization: `Bearer ${localStorage.getItem('token')}` }
    })
    console.log('Template data received:', res.data)
    template.value = res.data
    // 如果模板已經加載，但 iframe 已經 init 了，手動觸發 load
    if (drawioIframe.value) {
      console.log('Template loaded late, manually triggering draw.io load')
      postMessage({
        action: 'load',
        xml: res.data?.model_config_json || '',
        autosave: 1
      })
    }
  } catch (error: any) {
    console.error('Fetch template error details:', error.response || error)
    ElMessage.error(`獲取模板詳情失敗: ${error.response?.data?.detail || error.message}`)
  }
}

const goBack = () => {
  router.back()
}

const onIframeLoad = () => {
  console.log('draw.io iframe loaded')
}

const postMessage = (data: any) => {
  if (drawioIframe.value && drawioIframe.value.contentWindow) {
    drawioIframe.value.contentWindow.postMessage(JSON.stringify(data), '*')
  }
}

const handleMessage = async (event: MessageEvent) => {
  if (event.origin !== 'https://embed.diagrams.net' && event.origin !== 'https://www.draw.io') {
    return
  }

  try {
    const msg = JSON.parse(event.data)
    
    if (msg.event === 'configure') {
      // Send configuration
      postMessage({
        action: 'configure',
        config: {
          defaultFonts: ['Arial', 'Helvetica', 'Verdana', 'Times New Roman'],
          compressXml: true
        }
      })
    } else if (msg.event === 'init') {
      // Iframe is ready, load the data
      console.log('draw.io init, loading data...')
      postMessage({
        action: 'load',
        xml: template.value?.model_config_json || '',
        autosave: 1
      })
    } else if (msg.event === 'save') {
      // User clicked save
      console.log('draw.io save event')
      await saveTemplateData(msg.xml)
      if (msg.exit) {
        router.push('/app/admin/templates')
      }
    } else if (msg.event === 'exit') {
      router.push('/app/admin/templates')
    }
  } catch (e) {
    // Ignore non-JSON messages
  }
}

const saveTemplateData = async (xml: string) => {
  saving.value = true
  try {
    await axios.put(`/api/admin/template/edit/${templateId}`, {
      model_config_json: xml
    }, {
      headers: { Authorization: `Bearer ${localStorage.getItem('token')}` }
    })
    ElMessage.success('保存成功')
  } catch (error: any) {
    ElMessage.error('保存失敗')
    console.error(error)
  } finally {
    saving.value = false
  }
}

const saveAndExit = () => {
  // Trigger save in draw.io
  postMessage({ action: 'save', exit: true })
}

onMounted(async () => {
  await fetchTemplate()
  window.addEventListener('message', handleMessage)
})

onBeforeUnmount(() => {
  window.removeEventListener('message', handleMessage)
})
</script>

<style scoped>
.canvas-editor-container {
  height: 100vh;
  display: flex;
  flex-direction: column;
  background-color: #f5f7fa;
}

.editor-header {
  height: 60px;
  background-color: #fff;
  border-bottom: 1px solid #dcdfe6;
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 0 20px;
  flex-shrink: 0;
}

.header-left {
  display: flex;
  align-items: center;
  gap: 15px;
}

.template-name {
  font-size: 18px;
  font-weight: 600;
  color: #303133;
}

.iframe-wrapper {
  flex: 1;
  width: 100%;
  overflow: hidden;
}

#drawio-iframe {
  width: 100%;
  height: 100%;
}
</style>
