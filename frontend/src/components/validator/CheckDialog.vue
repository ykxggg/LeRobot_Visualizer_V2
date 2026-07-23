<template>
  <el-dialog
    title="数据集健康检查报告"
    :visible.sync="dialogVisible"
    width="800px"
    top="5vh"
    :close-on-click-modal="false"
    destroy-on-close
    class="check-dialog"
  >
    <div class="check-dialog-body">
      <!-- 加载中 -->
      <div v-if="loading" class="state-container">
        <svg class="spinner" viewBox="0 0 24 24" fill="none">
          <circle class="spinner-track" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4" />
          <path class="spinner-arc" fill="currentColor" d="M4 12a8 8 0 018-8v8H4z" />
        </svg>
        <p class="state-title">Running diagnostics...</p>
      </div>

      <!-- 错误 -->
      <div v-else-if="error" class="state-container">
        <div class="error-box">{{ error }}</div>
        <button class="btn-primary" @click="loadReport">Retry</button>
      </div>

      <!-- 报告区域 -->
      <template v-else>
        <div class="report-header">
          <div class="header-info">
            <p class="dataset-path">{{ report.dataset_path ?? '?' }}</p>
            <p class="dataset-stats">
              {{ report.total_episodes ?? '?' }} episodes ·
              {{ report.total_frames ?? '?' }} frames ·
              {{ report.fps ?? '?' }} FPS
            </p>
          </div>
          <div class="header-summary">
            <span class="summary-item pass">
              <span class="summary-count">{{ report.summary?.PASS ?? 0 }}</span>
              <span class="summary-label">PASS</span>
            </span>
            <span class="summary-item warn">
              <span class="summary-count">{{ report.summary?.WARN ?? 0 }}</span>
              <span class="summary-label">WARN</span>
            </span>
            <span class="summary-item fail">
              <span class="summary-count">{{ report.summary?.FAIL ?? 0 }}</span>
              <span class="summary-label">FAIL</span>
            </span>
            <span v-if="report.overall_severity" :class="['severity-badge', severityClass]">
              {{ report.overall_severity }}
            </span>
          </div>
        </div>

        <div class="checks-list">
          <div
            v-for="check in report.checks"
            :key="check.name"
            class="check-card"
          >
            <button
              type="button"
              :class="['check-card-header', cardClass(check.severity)]"
              @click="check._expanded = !check._expanded"
            >
              <span class="check-icon">{{ icon(check.severity) }}</span>
              <span class="check-name">{{ check.name }}</span>
              <span class="check-severity-tag">{{ check.severity }}</span>
              <svg
                v-if="hasDetails(check)"
                :class="['chevron', { rotated: check._expanded }]"
                width="14" height="14" viewBox="0 0 24 24"
                fill="none" stroke="currentColor" stroke-width="2"
              >
                <path stroke-linecap="round" stroke-linejoin="round" d="M19 9l-7 7-7-7" />
              </svg>
            </button>
            <div v-if="check._expanded && hasDetails(check)" class="check-card-details">
              <p
                v-for="(m, i) in nonPassMessages(check)"
                :key="i"
                :class="['detail-message', 'msg-' + m.severity.toLowerCase()]"
              >
                {{ m.message }}
              </p>
            </div>
          </div>
        </div>
      </template>
    </div>
  </el-dialog>
</template>

<script>
import { runDoctorDiagnostics } from '@/api/doctor'

export default {
  name: 'CheckDialog',
  props: {
    value: { type: Boolean, default: false }
  },
  data() {
    return {
      report: null,
      loading: false,
      error: null
    }
  },
  computed: {
    dialogVisible: {
      get() { return this.value },
      set(val) { this.$emit('input', val) }
    },
    severityClass() {
      const sev = this.report?.overall_severity
      if (sev === 'PASS') return 'sev-pass'
      if (sev === 'WARN') return 'sev-warn'
      return 'sev-fail'
    },
    datasetPath() {
      return this.$store.state.dataset.datasetPath
    }
  },
  watch: {
    value(val) {
      if (val) {
        this.loadReport()
      }
    }
  },
  created() {
    if (this.value) {
      this.loadReport()
    }
  },
  methods: {
    async loadReport() {
      this.loading = true
      this.error = null
      this.report = null
      try {
        const data = await runDoctorDiagnostics({
          local_path: this.datasetPath,
        })
        this.report = this.processReport(data)
      } catch (e) {
        this.error = e instanceof Error ? e.message : '请求失败，请检查后端服务是否启动'
      } finally {
        this.loading = false
      }
    },
    processReport(data) {
      const checks = (data.checks || []).map(c => ({ ...c, _expanded: false }))
      return { ...data, checks }
    },
    cardClass(severity) {
      switch (severity) {
        case 'PASS': return 'card-pass'
        case 'WARN': return 'card-warn'
        case 'FAIL': return 'card-fail'
        default: return 'card-unknown'
      }
    },
    icon(severity) {
      switch (severity) {
        case 'PASS': return '\u2713'
        case 'WARN': return '!'
        case 'FAIL': return '\u2717'
        default: return '?'
      }
    },
    hasDetails(check) {
      return (check.messages || []).some(m => m.severity !== 'PASS')
    },
    nonPassMessages(check) {
      return (check.messages || []).filter(m => m.severity !== 'PASS')
    }
  }
}
</script>

<style scoped>
.check-dialog-body {
  max-height: 70vh;
  display: flex;
  flex-direction: column;
  gap: 12px;
  overflow-y: auto;
  padding-right: 6px;
}

.check-dialog-body::-webkit-scrollbar {
  width: 6px;
}

.check-dialog-body::-webkit-scrollbar-thumb {
  background: #dcdfe6;
  border-radius: 3px;
}

.check-dialog-body::-webkit-scrollbar-thumb:hover {
  background: #c0c4cc;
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
  margin: 0;
}

.dataset-stats {
  font-size: 12px;
  color: #909399;
  margin: 0;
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

/* ---- 检查项列表 ---- */
.checks-list {
  display: flex;
  flex-direction: column;
  gap: 6px;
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

.card-pass .check-severity-tag { color: #67C23A; background: rgba(103,194,58,0.1); }
.card-warn .check-severity-tag { color: #E6A23C; background: rgba(230,162,60,0.1); }
.card-fail .check-severity-tag { color: #F56C6C; background: rgba(245,108,108,0.1); }

.chevron {
  width: 14px;
  height: 14px;
  flex-shrink: 0;
  transition: transform 0.2s;
}

.chevron.rotated {
  transform: rotate(180deg);
}

.check-card-details {
  padding: 8px 14px 14px 44px;
  border-top: 1px solid #ebeef5;
}

.detail-message {
  font-family: 'Consolas', 'Monaco', 'Courier New', monospace;
  font-size: 12px;
  line-height: 1.7;
  color: #606266;
  margin: 0;
  word-break: break-all;
}

.detail-message + .detail-message {
  margin-top: 4px;
}

.msg-pass { color: #67C23A; }
.msg-warn { color: #E6A23C; }
.msg-fail { color: #F56C6C; }

/* ---- 状态容器 ---- */
.state-container {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 16px;
  padding: 64px 0;
}

.state-title {
  font-size: 14px;
  color: #606266;
  margin: 0;
}

.spinner {
  width: 32px;
  height: 32px;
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

.btn-primary {
  padding: 8px 20px;
  border: none;
  border-radius: 6px;
  background: #409EFF;
  color: #fff;
  font-size: 13px;
  font-weight: 600;
  cursor: pointer;
  transition: background 0.15s;
}

.btn-primary:hover {
  background: #66b1ff;
}
</style>
