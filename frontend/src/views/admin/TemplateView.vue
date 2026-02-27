<template>
  <div class="template-view-container">
    <div class="header-section">
      <el-button @click="$router.back()" class="back-btn">
        <el-icon><ArrowLeft /></el-icon> 返回列表
      </el-button>
      <h2>模板詳情預覽</h2>
    </div>

    <div class="flowchart-canvas">
      <!-- Far Left Header Box -->
      <div class="left-sidebar">
        <!-- 填寫指引相關 -->
        <div class="guide-container">
          <div class="guide-title">填寫指引相關</div>
          <div class="guide-subtitle">(本部分內容提審時請刪除)</div>
          <div class="guide-buttons">
            <div class="guide-btn btn-blue">
              <span>點擊查看填寫參考範本</span>
              <span>(王老吉品牌9步)</span>
            </div>
            <div class="guide-btn btn-black">
              <span>點擊查看使用指南</span>
              <span>(填寫流程規範)</span>
            </div>
          </div>
        </div>

        <!-- 統計表格 -->
        <div class="stats-container">
          <div class="stats-title">全美餐飲及食品相關產業企業數量與從業人員統計</div>
          <table class="stats-table">
            <thead>
              <tr>
                <th>類別</th>
                <th>版塊</th>
                <th>Metis版（自行檢索版）</th>
              </tr>
            </thead>
            <tbody>
              <tr>
                <td rowspan="2" class="cat-cell">餐廳及外賣服務</td>
                <td>企業數量</td>
                <td class="num-cell">1,000,000</td>
              </tr>
              <tr>
                <td>從業人員規模</td>
                <td class="num-cell">15,000,000</td>
              </tr>
              <tr>
                <td rowspan="2" class="cat-cell">食品製造企業</td>
                <td>企業數量</td>
                <td class="num-cell">38,000</td>
              </tr>
              <tr>
                <td>從業人員規模</td>
                <td class="num-cell">1,300,000</td>
              </tr>
              <tr>
                <td rowspan="2" class="cat-cell">食品批發商</td>
                <td>企業數量</td>
                <td class="num-cell">35,000</td>
              </tr>
              <tr>
                <td>從業人員規模</td>
                <td class="num-cell">900,000</td>
              </tr>
              <tr>
                <td rowspan="2" class="cat-cell">食品零售商</td>
                <td>企業數量</td>
                <td class="num-cell">150,000</td>
              </tr>
              <tr>
                <td>從業人員規模</td>
                <td class="num-cell">3,200,000</td>
              </tr>
              <tr>
                <td rowspan="2" class="cat-cell">餐飲設備及服務供應商</td>
                <td>企業數量</td>
                <td class="num-cell">15,000</td>
              </tr>
              <tr>
                <td>從業人員規模</td>
                <td class="num-cell">250,000</td>
              </tr>
              <tr>
                <td rowspan="2" class="cat-cell">農業（農場）</td>
                <td>企業數量</td>
                <td class="num-cell">2,000,000</td>
              </tr>
              <tr>
                <td>從業人員規模</td>
                <td class="num-cell">2,100,000</td>
              </tr>
              <tr>
                <td rowspan="2" class="cat-cell">食品原材料加工</td>
                <td>企業數量</td>
                <td class="num-cell">50,000</td>
              </tr>
              <tr>
                <td>從業人員規模</td>
                <td class="num-cell">800,000</td>
              </tr>
              <tr>
                <td rowspan="2" class="cat-cell">食品運輸物流</td>
                <td>企業數量</td>
                <td class="num-cell">100,000</td>
              </tr>
              <tr>
                <td>從業人員規模</td>
                <td class="num-cell">700,000</td>
              </tr>
              <tr>
                <td rowspan="2" class="cat-cell">食品科技/諮詢服務</td>
                <td>企業數量</td>
                <td class="num-cell">15,000</td>
              </tr>
              <tr>
                <td>從業人員規模</td>
                <td class="num-cell">150,000</td>
              </tr>
            </tbody>
          </table>
          <div class="stats-footer">**數據來源Metis，AB人群設計時可作參考</div>
        </div>
      </div>

      <!-- Main Flow Area -->
      <div class="flow-main">
        <div class="flow-body">
          <!-- Left Section: 品牌核心路徑 (品牌維度) -->
          <div class="section-container section-left">
            <div class="section-content">
              <div class="main-horizontal-flow">
                <!-- 1 市場定位 -->
                <div class="box-wrapper">
                  <div class="box-title">1 市場定位</div>
                  <div class="box box-1">
                    <div class="inner-fields-display">
                      <div v-for="field in node1Fields" :key="field.field_id" class="display-item">
                        <div class="display-label">{{ field.field_name }}</div>
                        <div class="display-value">{{ fillData[field.field_id] || '---' }}</div>
                      </div>
                    </div>
                  </div>
                </div>

                <!-- Arrow 1 to 2 -->
                <div class="h-arrow-simple">
                  <div class="arrow arrow-right"></div>
                </div>

                <!-- 2 品牌對內表達 -->
                <div class="box-wrapper">
                  <div class="box-title">2 品牌對內表達</div>
                  <div class="box box-2"></div>
                </div>

                <!-- Arrows 2 to 3 -->
                <div class="h-connector-double">
                  <div class="arrow-with-label-horiz">
                    <div class="label-above">認同 & 認可</div>
                    <div class="arrow arrow-right-med"></div>
                  </div>
                  <div class="arrow-with-label-horiz">
                    <div class="label-below">反饋 & 優化</div>
                    <div class="arrow arrow-left-med"></div>
                  </div>
                </div>

                <!-- Dashed Container (3, 4, 5, 6) -->
                <div class="dashed-outer-container relative">
                  <div class="box-wrapper center">
                    <div class="box-title">3 內部成員</div>
                    <div class="box box-3"></div>
                  </div>

                  <div class="v-arrows-group">
                    <div class="v-arrow-item">
                      <div class="arrow arrow-down"></div>
                      <div class="v-label">執行服務</div>
                    </div>
                    <div class="v-arrow-item">
                      <div class="arrow arrow-up"></div>
                      <div class="v-label">收集問題</div>
                    </div>
                  </div>

                  <div class="inner-dashed-box">
                    <div class="box-stack">
                      <div class="box-wrapper">
                        <div class="box-title">4 解決方案</div>
                        <div class="box box-small"></div>
                      </div>
                      <div class="box-wrapper">
                        <div class="box-title">5 產品優化</div>
                        <div class="box box-small"></div>
                      </div>
                      <div class="box-wrapper">
                        <div class="box-title">6 服務提升</div>
                        <div class="box box-small"></div>
                      </div>
                    </div>
                  </div>

                  <!-- Right Side Branching Arrows -->
                  <div class="side-branch-container">
                    <div class="main-vertical-line"></div>
                    <div class="branch-item branch-5">
                      <div class="branch-label">打磨產品</div>
                      <div class="arrow arrow-left"></div>
                    </div>
                    <div class="branch-item branch-6">
                      <div class="branch-label">服務提升</div>
                      <div class="arrow arrow-left"></div>
                    </div>
                  </div>
                </div>
              </div>
            </div>
            <div class="section-footer">品牌核心路徑 (品牌維度)</div>
          </div>

          <!-- Central Connecting Arrows -->
          <div class="central-connectors">
            <div class="divider-line"></div>
            <div class="c-arrow-item">
              <div class="c-label">員工分享 & 到場體驗<br/>認知 + 認可</div>
              <div class="arrow arrow-right-med"></div>
            </div>
            <div class="c-arrow-item">
              <div class="c-label">到場體驗<br/>認知 + 認可</div>
              <div class="arrow arrow-right-med"></div>
            </div>
            <div class="c-arrow-item">
              <div class="c-label">邀約體驗 & 推廣<br/>認知 + 認可</div>
              <div class="arrow arrow-right-med"></div>
            </div>
          </div>

          <!-- Right Section: 品牌定義與落地 (數據維度) -->
          <div class="section-container section-right">
            <div class="section-content">
              <div class="complex-flow-right">
                <!-- 7 消費者用戶心智/傳播 -->
                <div class="box-wrapper">
                  <div class="box-title">7 消費者用戶心智/傳播</div>
                  <div class="box box-7"></div>
                </div>

                <!-- Central Flow with 8 and connectors -->
                <div class="flow-middle-group">
                  <div class="box-wrapper box-8-wrapper">
                    <div class="box-title">8 裂變傳播</div>
                    <div class="box box-8"></div>
                  </div>
                  <div class="t-connector">
                    <div class="h-line"></div>
                    <div class="v-line"></div>
                  </div>
                </div>

                <!-- 9 挖新客戶/用戶 (B人群) -->
                <div class="box-wrapper">
                  <div class="box-title">9 挖新客戶/用戶 (B人群)</div>
                  <div class="box box-9"></div>
                </div>

                <!-- Feedback Loop -->
                <div class="feedback-arrow-system">
                  <div class="feedback-label">反饋機制</div>
                  <div class="arrow arrow-left-feedback">
                    <div class="arrow-left-feedback-connector"></div>
                  </div>
                </div>
              </div>
            </div>
            <div class="section-footer">品牌定義與落地 (數據維度)</div>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { ArrowLeft } from '@element-plus/icons-vue'

const node1Fields = ref<any[]>([])
const fillData = ref<Record<number, string>>({})

onMounted(() => {
  // 從 localStorage 獲取數據 (用於模擬預覽)
  const savedFields = localStorage.getItem('mock_field_config')
  const savedData = localStorage.getItem('mock_fill_data')
  
  if (savedFields) {
    const allFields = JSON.parse(savedFields)
    node1Fields.value = allFields.filter((f: any) => f.attach_node_id === '1')
  }
  
  if (savedData) {
    fillData.value = JSON.parse(savedData)
  }
})
</script>

<style scoped>
.template-view-container {
  padding: 20px;
  background-color: #f8faff;
  min-height: calc(100vh - 100px);
}

.header-section {
  display: flex;
  align-items: center;
  gap: 20px;
  margin-bottom: 30px;
}

.back-btn {
  border-radius: 8px;
}

.flowchart-canvas {
  display: flex;
  gap: 60px;
  padding: 40px;
  background: white;
  border-radius: 16px;
  box-shadow: 0 4px 20px rgba(0,0,0,0.05);
  overflow-x: auto;
  min-width: 1400px;
}

.left-sidebar {
  display: flex;
  flex-direction: column;
  gap: 30px;
  width: 400px;
  flex-shrink: 0;
}

/* 填寫指引相關樣式 */
.guide-container {
  border: 1px dashed #999;
  border-radius: 12px;
  padding: 20px;
  text-align: center;
  background: white;
}

.guide-title {
  color: #d00000;
  font-size: 28px;
  font-weight: 800;
  margin-bottom: 5px;
}

.guide-subtitle {
  color: #000;
  font-size: 16px;
  font-weight: bold;
  margin-bottom: 20px;
}

.guide-buttons {
  display: flex;
  gap: 15px;
  justify-content: center;
}

.guide-btn {
  padding: 12px 15px;
  border-radius: 10px;
  color: white;
  font-size: 13px;
  font-weight: bold;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  line-height: 1.4;
  cursor: pointer;
  min-width: 140px;
}

.btn-blue {
  background-color: #0b4a7d;
}

.btn-black {
  background-color: #000;
}

/* 統計表格樣式 */
.stats-container {
  background: white;
}

.stats-title {
  font-size: 20px;
  font-weight: 800;
  margin-bottom: 10px;
  color: #000;
}

.stats-table {
  width: 100%;
  border-collapse: collapse;
  font-size: 12px;
  border: 1px solid #000;
}

.stats-table th {
  background-color: #000;
  color: white;
  padding: 8px;
  border: 1px solid #333;
  font-weight: normal;
}

.stats-table td {
  border: 1px solid #ccc;
  padding: 5px 10px;
  color: #333;
}

.cat-cell {
  text-align: center;
  font-weight: bold;
  background-color: white;
  width: 120px;
}

.num-cell {
  text-align: right;
  width: 100px;
}

.stats-footer {
  text-align: right;
  font-size: 11px;
  font-weight: bold;
  margin-top: 5px;
  color: #000;
}

.flow-main {
  flex: 1;
  display: flex;
  flex-direction: column;
}

.flow-body {
  display: flex;
  align-items: center;
  gap: 30px;
}

.section-container {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 20px;
}

.section-content {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 10px;
}

.section-footer {
  width: 100%;
  text-align: center;
  font-weight: bold;
  font-size: 16px;
  border-top: 1px solid #333;
  padding-top: 10px;
  margin-top: 20px;
}

/* 左側佈局修復 */
.main-horizontal-flow {
  display: flex;
  align-items: flex-start;
  gap: 20px;
}

.h-arrow-simple {
  display: flex;
  align-items: center;
  height: 120px; /* Match box height */
  margin-top: 25px; /* Offset for title height */
}

.h-connector-double {
  display: flex;
  flex-direction: column;
  gap: 15px;
  height: 120px; /* Match box height */
  justify-content: center;
  margin-top: 25px; /* Offset for title height */
}

.arrow-with-label-horiz {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 5px;
}

.label-above, .label-below {
  font-size: 11px;
  font-weight: bold;
  white-space: nowrap;
}

.dashed-outer-container {
  border: 1px dashed #999;
  padding: 20px;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 15px;
}

.v-arrows-group {
  display: flex;
  gap: 40px;
}

.v-arrow-item {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 5px;
}

.v-label {
  font-size: 11px;
  font-weight: bold;
}

.inner-dashed-box {
  border: 1px solid #ccc;
  padding: 15px;
  border-radius: 8px;
}

.relative {
  position: relative;
}

.side-branch-container {
  position: absolute;
  right: -60px;
  top: 100px; /* Adjust to align with Box 3 right side */
  height: 550px;
  width: 60px;
}

.main-vertical-line {
  position: absolute;
  right: 0;
  top: 0;
  bottom: 0;
  width: 1px;
  background: #333;
}

.main-vertical-line::before {
  content: '';
  position: absolute;
  top: 0;
  right: 0;
  width: 60px;
  height: 1px;
  background: #333;
}

.branch-item {
  position: absolute;
  right: 0;
  width: 60px;
  display: flex;
  flex-direction: column;
  align-items: flex-end;
}

.branch-5 {
  top: 315px; /* Align with box 5 center */
}

.branch-6 {
  top: 445px; /* Align with box 6 center */
}

.branch-label {
  font-size: 11px;
  font-weight: bold;
  margin-bottom: 5px;
  margin-right: 10px;
  white-space: nowrap;
}

.box-stack {
  display: flex;
  flex-direction: column;
  gap: 20px;
}

.side-labeled {
  display: flex;
  align-items: center;
  gap: 10px;
}

.side-label {
  font-size: 12px;
  font-weight: bold;
  position: relative;
  padding-left: 30px;
}

.side-label::before {
  content: '';
  position: absolute;
  left: 0;
  top: 50%;
  width: 25px;
  height: 1px;
  background: #333;
}

.side-label::after {
  content: '';
  position: absolute;
  left: 20px;
  top: calc(50% - 4px);
  border-left: 6px solid #333;
  border-top: 4px solid transparent;
  border-bottom: 4px solid transparent;
}

/* 中間連接箭頭 */
.central-connectors {
  display: flex;
  flex-direction: column;
  gap: 45px;
  padding-top: 310px;
  position: relative;
  margin-right: -25px; /* 讓箭頭完全觸碰 7 號框 */
  z-index: 5;
}

.divider-line {
  position: absolute;
  left: -30px;
  top: 0;
  bottom: 0;
  width: 1px;
  border-left: 1px dotted #999;
}

.c-arrow-item {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 5px;
  width: 160px;
}

.c-label {
  font-size: 12px;
  font-weight: bold;
  text-align: center;
  line-height: 1.2;
}

/* 右側佈局修復 */
.complex-flow-right {
  display: flex;
  align-items: center;
  gap: 80px; /* 增加框框之間的間距 */
  position: relative;
  padding-bottom: 100px;
  padding-left: 40px;
}

.flow-middle-group {
  display: flex;
  flex-direction: column;
  align-items: center;
  width: 240px; /* 增加中間區域寬度 */
}

.box-8-wrapper {
  margin-bottom: 40px; /* 增加 8 號框與連線的垂直間距 */
}

.t-connector {
  position: relative;
  width: 100%;
  height: 60px; /* 增加連接線高度 */
}

.h-line {
  position: absolute;
  top: 50%;
  left: -80px; /* 根據新的 gap 調整 */
  right: -80px; /* 根據新的 gap 調整 */
  height: 1px;
  background: #333;
}

.h-line::after {
  content: '';
  position: absolute;
  right: 0;
  top: -4px;
  border-left: 6px solid #333;
  border-top: 4px solid transparent;
  border-bottom: 4px solid transparent;
}

.v-line {
  position: absolute;
  top: -40px; /* 增加垂直線高度 */
  left: 50%;
  width: 1px;
  height: 60px;
  background: #333;
}

.v-line::after {
  content: '';
  position: absolute;
  bottom: 0;
  left: -4px;
  border-top: 6px solid #333;
  border-left: 4px solid transparent;
  border-right: 4px solid transparent;
}

.feedback-arrow-system {
  position: absolute;
  bottom: -20px; /* 向下移動一點 */
  left: 150px; /* 7 號框的中心點 (300/2) */
  right: 150px; /* 9 號框的中心點 (300/2) */
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 10px;
}

.feedback-label {
  font-size: 11px;
  font-weight: bold;
}

.arrow-left-feedback {
  width: 100%;
  height: 1px;
  background: #333;
  position: relative;
}

.arrow-left-feedback::after {
  content: '';
  position: absolute;
  left: 0;
  top: -4px;
  /* 移除原本的箭頭，改由 connector 提供 */
}

.arrow-left-feedback::before {
  content: '';
  position: absolute;
  right: 0;
  bottom: 0;
  width: 1px;
  height: 80px; /* 增加垂直高度以對齊 9 號框底部 */
  background: #333;
}

.arrow-left-feedback-connector {
  position: absolute;
  left: 0;
  bottom: 0;
  width: 1px;
  height: 60px; /* 增加高度以對齊 7 號框底部 */
  background: #333;
}

.arrow-left-feedback-connector::after {
  content: '';
  position: absolute;
  top: 0;
  left: -4px;
  border-bottom: 6px solid #333;
  border-left: 4px solid transparent;
  border-right: 4px solid transparent;
}

/* 通用組件 */
.box-wrapper {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.box-wrapper.center {
  align-items: center;
}

.box-title {
  font-weight: bold;
  font-size: 14px;
  text-align: center;
}

.box {
  background: white;
  border: 1px solid #000;
  border-radius: 4px;
}

.box-1 { width: 160px; height: 120px; }
.box-1 {
  background-color: #fff;
  border: 1px solid #ccc;
  display: flex;
  flex-direction: column;
  padding: 10px;
  overflow-y: auto;
}

.inner-fields-display {
  display: flex;
  flex-direction: column;
  gap: 8px;
  width: 100%;
}

.display-item {
  display: flex;
  flex-direction: column;
  text-align: left;
}

.display-label {
  font-size: 11px;
  font-weight: bold;
  color: #666;
  white-space: normal;
  word-break: break-all;
  line-height: 1.2;
}

.display-value {
  font-size: 12px;
  color: #333;
  padding-left: 4px;
  border-left: 2px solid #409eff;
  margin-top: 2px;
  white-space: normal;
  word-break: break-all;
}

.box-2 { width: 160px; height: 120px; }
.box-3 { width: 240px; height: 180px; }
.box-small { width: 200px; height: 80px; }
.box-7 { width: 260px; height: 450px; }
.box-8 { width: 240px; height: 140px; }
.box-9 { width: 240px; height: 220px; }

.arrow {
  position: relative;
  background: #333;
}

.arrow-right { width: 40px; height: 1px; }
.arrow-right::after {
  content: '';
  position: absolute;
  right: -5px;
  top: -4px;
  border-left: 6px solid #333;
  border-top: 4px solid transparent;
  border-bottom: 4px solid transparent;
}

.arrow-right-long { width: 100px; height: 1px; }
.arrow-right-long::after {
  content: '';
  position: absolute;
  right: -5px;
  top: -4px;
  border-left: 6px solid #333;
  border-top: 4px solid transparent;
  border-bottom: 4px solid transparent;
}

.arrow-right-med { 
  width: 110px; /* 增加長度 */
  height: 1px; 
  background: #333;
  position: relative;
}
.arrow-right-med::after {
  content: '';
  position: absolute;
  right: -5px;
  top: -4px;
  border-left: 6px solid #333;
  border-top: 4px solid transparent;
  border-bottom: 4px solid transparent;
}

.arrow-left-long { width: 100px; height: 1px; }
.arrow-left-long::after {
  content: '';
  position: absolute;
  left: -5px;
  top: -4px;
  border-right: 6px solid #333;
  border-top: 4px solid transparent;
  border-bottom: 4px solid transparent;
}

.arrow-left-med { width: 60px; height: 1px; }
.arrow-left-med::after {
  content: '';
  position: absolute;
  left: -5px;
  top: -4px;
  border-right: 6px solid #333;
  border-top: 4px solid transparent;
  border-bottom: 4px solid transparent;
}

.arrow-left-super-long { width: 600px; height: 1px; }
.arrow-left-super-long::after {
  content: '';
  position: absolute;
  left: -5px;
  top: -4px;
  border-right: 6px solid #333;
  border-top: 4px solid transparent;
  border-bottom: 4px solid transparent;
}

.arrow-down { width: 1px; height: 40px; }
.arrow-down::after {
  content: '';
  position: absolute;
  bottom: -5px;
  left: -4px;
  border-top: 6px solid #333;
  border-left: 4px solid transparent;
  border-right: 4px solid transparent;
}

.arrow-up { width: 1px; height: 40px; }
.arrow-up::after {
  content: '';
  position: absolute;
  top: -5px;
  left: -4px;
  border-bottom: 6px solid #333;
  border-left: 4px solid transparent;
  border-right: 4px solid transparent;
}
</style>
