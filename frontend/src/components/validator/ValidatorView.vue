<template>
  <div class="validator-view">
    <!-- ===== 未配置后端 ===== -->
    <div v-if="!backendEnabled" class="state-container">
      <div class="state-content">
        <p class="state-title">Doctor backend not configured</p>
        <p class="state-hint">
          Set <code>VITE_DOCTOR_BACKEND_URL</code> in your environment
          to enable dataset diagnostics.
        </p>
      </div>
    </div>

    <!-- ===== 错误状态 ===== -->
    <div v-else-if="error" class="state-container">
      <div class="state-content">
        <div class="error-box">{{ error }}</div>
        <button class="btn-primary" @click="runDiagnostics">Retry</button>
      </div>
    </div>

    <!-- ===== 加载中 ===== -->
    <div v-else-if="loading" class="state-container">
      <div class="state-content">
        <svg class="spinner" viewBox="0 0 24 24" fill="none">
          <circle class="spinner-track" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4" />
          <path class="spinner-arc" fill="currentColor" d="M4 12a8 8 0 018-8v8H4z" />
        </svg>
        <p class="state-title">Running diagnostics...</p>
      </div>
    </div>

    <!-- ===== 未生成报告 ===== -->
    <div v-else-if="!report" class="state-container">
      <div class="state-content">
        <p class="state-title">Ready to run diagnostics</p>
        <button class="btn-primary" @click="runDiagnostics">Run Diagnostics</button>
      </div>
    </div>

    <!-- ===== 诊断报告 ===== -->
    <div v-else class="report-layout">
      <!-- 报告头部：数据集信息 + 汇总 -->
      <div class="report-header">
        <div class="header-info">
          <p class="dataset-path">{{ report.dataset_path }}</p>
          <p class="dataset-stats">
            {{ report.total_episodes ?? '?' }} episodes ·
            {{ report.total_frames ?? '?' }} frames ·
            {{ report.fps ?? '?' }} FPS
          </p>
        </div>
        <div class="header-summary">
          <span class="summary-item pass">
            <span class="summary-count">{{ passCount }}</span>
            <span class="summary-label">PASS</span>
          </span>
          <span class="summary-item warn">
            <span class="summary-count">{{ warnCount }}</span>
            <span class="summary-label">WARN</span>
          </span>
          <span class="summary-item fail">
            <span class="summary-count">{{ failCount }}</span>
            <span class="summary-label">FAIL</span>
          </span>
          <span :class="['severity-badge', severityClass]">
            {{ report.overall_severity }}
          </span>
        </div>
      </div>

      <!-- 控制栏 -->
      <div class="controls-bar">
        <div class="control-group">
          <label class="control-label">Max episodes</label>
          <input
            type="number"
            class="control-input short"
            :value="maxEpisodes"
            @input="maxEpisodes = Number($event.target.value) || 1"
            min="1"
            max="500"
          />
        </div>
        <div class="control-group">
          <label class="control-label">Checks</label>
          <input
            type="text"
            class="control-input wide"
            :value="checksFilter"
            @input="checksFilter = $event.target.value"
            placeholder="metadata,temporal,actions"
          />
        </div>
        <button
          class="btn-primary sm"
          :disabled="loading"
          @click="runDiagnostics"
        >
          {{ loading ? 'Running...' : 'Run' }}
        </button>
      </div>

      <!-- 检查项列表 -->
      <div class="checks-list">
        <CheckCard
          v-for="check in report.checks"
          :key="check.name"
          :check="check"
        />
      </div>
    </div>
  </div>
</template>

<script>
import { isDoctorBackendEnabled, runDoctorDiagnostics } from '@/api/doctor'

/**
 * 根据严重级别返回 CSS class
 */
function severityColor(severity) {
  switch (severity) {
    case 'PASS': return 'card-pass'
    case 'WARN': return 'card-warn'
    case 'FAIL': return 'card-fail'
    default:     return 'card-unknown'
  }
}

function severityIcon(severity) {
  switch (severity) {
    case 'PASS': return '\u2713'   // ✓
    case 'WARN': return '!'        // !
    case 'FAIL': return '\u2717'   // ✗
    default:     return '?'        // ?
  }
}

/**
 * 获取检查项的第一条非 PASS 消息
 */
function getFirstMessage(check) {
  const nonPass = (check.messages || []).find((m) => m.severity !== 'PASS')
  return nonPass?.message ?? null
}

/**
 * 检查项卡片子组件
 */
const CheckCard = {
  name: 'CheckCard',
  props: {
    check: { type: Object, required: true }
  },
  data() {
    return { expanded: false }
  },
  computed: {
    nonPassMessages() {
      return (this.check.messages || []).filter((m) => m.severity !== 'PASS')
    },
    hasDetails() {
      return this.nonPassMessages.length > 0
    },
    cardClass() {
      return severityColor(this.check.severity)
    },
    icon() {
      return severityIcon(this.check.severity)
    }
  },
  template: `
    <div class="check-card">
      <button
        type="button"
        :class="['check-card-header', cardClass]"
        @click="expanded = !expanded"
      >
        <span class="check-icon">{{ icon }}</span>
        <span class="check-name">{{ check.name }}</span>
        <span class="check-severity-tag">{{ check.severity }}</span>
        <svg
          v-if="hasDetails"
          :class="['chevron', { rotated: expanded }]"
          width="14" height="14" viewBox="0 0 24 24"
          fill="none" stroke="currentColor" stroke-width="2"
        >
          <path stroke-linecap="round" stroke-linejoin="round" d="M19 9l-7 7-7-7" />
        </svg>
      </button>
      <div v-if="expanded && hasDetails" class="check-card-details">
        <p v-for="(m, i) in nonPassMessages" :key="i" class="detail-message">
          {{ m.message }}
        </p>
      </div>
    </div>
  `
}

export default {
  name: 'ValidatorView',
  components: { CheckCard },
  data() {
    return {
      backendEnabled: false,
      loading: false,
      error: null,
      report: null,
      maxEpisodes: 20,
      checksFilter: ''
    }
  },
  computed: {
    passCount() {
      return this.report?.summary?.PASS ?? 0
    },
    warnCount() {
      return this.report?.summary?.WARN ?? 0
    },
    failCount() {
      return this.report?.summary?.FAIL ?? 0
    },
    severityClass() {
      const sev = this.report?.overall_severity
      if (sev === 'PASS') return 'sev-pass'
      if (sev === 'WARN') return 'sev-warn'
      return 'sev-fail'
    }
  },
  created() {
    this.backendEnabled = isDoctorBackendEnabled()
    // 即使没有独立配置 doctor 后端 URL，也尝试调用（回退到 /api/doctor）
    if (!this.backendEnabled) {
      // 尝试通过常规 API 路径调用
      this.tryDefaultEndpoint()
    }
  },
  methods: {
    async tryDefaultEndpoint() {
      try {
        await runDoctorDiagnostics({ maxEpisodes: 1 })
        // 如果请求成功，说明后端可用
        this.backendEnabled = true
        // 重新运行完整诊断
        this.runDiagnostics()
      } catch {
        // 默认端点不可用，保持未配置状态
        this.backendEnabled = false
      }
    },

    async runDiagnostics() {
      this.loading = true
      this.error = null
      this.report = null
      try {
        const result = await runDoctorDiagnostics({
          maxEpisodes: this.maxEpisodes,
          checks: this.checksFilter || undefined
        })
        this.report = result
      } catch (e) {
        this.error = e instanceof Error ? e.message : 'Unknown error'
      } finally {
        this.loading = false
      }
    }
  }
}
</script>

<style scoped>
/* ============================================================
   ValidatorView — 诊断面板样式
   参考 huggingface/lerobot-dataset-visualizer doctor-panel.tsx
   ============================================================ */

.validator-view {
  flex: 1;
  display: flex;
  flex-direction: column;
  overflow: hidden;
  background: #f0f2f5;
  padding: 16px;
}

/* ---- 通用状态容器 ---- */
.state-container {
  flex: 1;
  display: flex;
  align-items: center;
  justify-content: center;
}

.state-content {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 12px;
}

.state-title {
  font-size: 14px;
  color: #606266;
}

.state-hint {
  font-size: 12px;
  color: #909399;
}

.state-hint code {
  color: #409EFF;
  background: rgba(64,158,255,0.1);
  padding: 1px 6px;
  border-radius: 3px;
  font-family: monospace;
  font-size: 12px;
}

/* ---- 错误盒子 ---- */
.error-box {
  max-width: 500px;
  color: #f56c6c;
  font-size: 13px;
  text-align: center;
  background: rgba(245,108,108,0.08);
  border: 1px solid rgba(245,108,108,0.25);
  border-radius: 6px;
  padding: 12px 16px;
  word-break: break-all;
}

/* ---- 旋转动画 ---- */
.spinner {
  width: 28px;
  height: 28px;
  color: #409EFF;
  animation: spin 1s linear infinite;
}

.spinner-track {
  opacity: 0.25;
}

.spinner-arc {
  opacity: 0.75;
}

@keyframes spin {
  to { transform: rotate(360deg); }
}

/* ---- 主要按钮 ---- */
.btn-primary {
  padding: 8px 20px;
  border: none;
  border-radius: 6px;
  background: #409EFF;
  color: #fff;
  font-size: 13px;
  font-weight: 600;
  cursor: pointer;
  transition: background 0.15s, transform 0.1s;
}

.btn-primary:hover {
  background: #66b1ff;
}

.btn-primary:active {
  transform: scale(0.97);
}

.btn-primary:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.btn-primary.sm {
  padding: 5px 12px;
  font-size: 12px;
}

/* ---- 报告布局 ---- */
.report-layout {
  flex: 1;
  display: flex;
  flex-direction: column;
  gap: 12px;
  overflow: hidden;
}

/* ---- 报告头部 ---- */
.report-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  background: #fff;
  border: 1px solid #e4e7ed;
  border-radius: 6px;
  padding: 12px 16px;
  flex-shrink: 0;
}

.header-info {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.dataset-path {
  font-size: 12px;
  color: #909399;
  font-family: monospace;
}

.dataset-stats {
  font-size: 12px;
  color: #909399;
}

.header-summary {
  display: flex;
  align-items: center;
  gap: 14px;
}

.summary-item {
  display: flex;
  align-items: center;
  gap: 4px;
  font-size: 12px;
}

.summary-count {
  font-weight: 700;
}

.summary-label {
  color: #909399;
}

.summary-item.pass .summary-count { color: #67C23A; }
.summary-item.warn .summary-count { color: #E6A23C; }
.summary-item.fail .summary-count { color: #F56C6C; }

.severity-badge {
  font-size: 10px;
  font-weight: 700;
  letter-spacing: 0.5px;
  text-transform: uppercase;
  padding: 2px 8px;
  border-radius: 4px;
  margin-left: 6px;
}

.sev-pass { color: #67C23A; background: rgba(103,194,58,0.1); }
.sev-warn { color: #E6A23C; background: rgba(230,162,60,0.1); }
.sev-fail { color: #F56C6C; background: rgba(245,108,108,0.1); }

/* ---- 控制栏 ---- */
.controls-bar {
  display: flex;
  align-items: center;
  gap: 14px;
  flex-shrink: 0;
}

.control-group {
  display: flex;
  align-items: center;
  gap: 6px;
}

.control-label {
  font-size: 10px;
  color: #909399;
  text-transform: uppercase;
  letter-spacing: 0.5px;
  white-space: nowrap;
}

.control-input {
  padding: 4px 8px;
  border: 1px solid #dcdfe6;
  border-radius: 4px;
  font-size: 12px;
  color: #606266;
  background: #fff;
  outline: none;
  transition: border-color 0.2s;
}

.control-input:focus {
  border-color: #409EFF;
}

.control-input.short {
  width: 64px;
}

.control-input.wide {
  min-width: 160px;
}

.control-input::placeholder {
  color: #c0c4cc;
}

/* ---- 检查项列表 ---- */
.checks-list {
  flex: 1;
  display: flex;
  flex-direction: column;
  gap: 6px;
  overflow-y: auto;
  padding-right: 4px;
}

.checks-list::-webkit-scrollbar {
  width: 4px;
}

.checks-list::-webkit-scrollbar-thumb {
  background: #dcdfe6;
  border-radius: 2px;
}

/* ---- 检查项卡片 ---- */
.check-card {
  border: 1px solid #e4e7ed;
  border-radius: 6px;
  overflow: hidden;
  background: #fff;
}

.check-card-header {
  width: 100%;
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 10px 14px;
  border: none;
  background: transparent;
  cursor: pointer;
  text-align: left;
  transition: background 0.15s;
}

.check-card-header:hover {
  background: #f5f7fa;
}

.check-icon {
  width: 20px;
  text-align: center;
  font-family: monospace;
  font-size: 14px;
  font-weight: 700;
  flex-shrink: 0;
}

.card-pass .check-icon { color: #67C23A; }
.card-warn .check-icon { color: #E6A23C; }
.card-fail .check-icon { color: #F56C6C; }

.check-name {
  flex: 1;
  font-size: 13px;
  font-weight: 500;
  color: #303133;
}

.check-severity-tag {
  font-size: 10px;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.3px;
  padding: 1px 6px;
  border-radius: 3px;
  flex-shrink: 0;
}

.card-pass .check-severity-tag {
  color: #67C23A;
  background: rgba(103,194,58,0.1);
}

.card-warn .check-severity-tag {
  color: #E6A23C;
  background: rgba(230,162,60,0.1);
}

.card-fail .check-severity-tag {
  color: #F56C6C;
  background: rgba(245,108,108,0.1);
}

.chevron {
  flex-shrink: 0;
  transition: transform 0.2s;
  color: #c0c4cc;
}

.chevron.rotated {
  transform: rotate(180deg);
}

.check-card-details {
  padding: 4px 14px 12px;
  border-top: 1px solid #ebeef5;
}

.detail-message {
  font-family: monospace;
  font-size: 12px;
  color: #909399;
  line-height: 1.7;
  margin: 0;
}
</style>
