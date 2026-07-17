<template>
  <div class="json-panel-container">
    <div class="json-toolbar">
      <el-button size="mini" @click="copyJson">{{ copyBtnText }}</el-button>
      <el-button size="mini" @click="formatJson">
        {{ isFormatted ? '压缩' : '格式化' }}
      </el-button>
    </div>
    <div class="json-content" ref="jsonContent">
      <pre class="json-pre" v-html="formattedJson"></pre>
    </div>
  </div>
</template>

<script>
import { mapState, mapGetters } from 'vuex'
import { debounce } from '@/utils'

export default {
  name: 'JsonPanel',
  data() {
    return {
      isFormatted: true,
      copyBtnText: '复制',
      rawJsonStr: ''
    }
  },
  computed: {
    ...mapState('player', ['currentFrameIndex', 'totalFrames']),
    ...mapGetters('dataset', ['currentFrameData']),
    /** 带语法高亮的 JSON 字符串 */
    formattedJson() {
      const data = this.currentFrameData
      if (!data) return '<span style="color:#666">暂无帧数据</span>'

      try {
        const str = this.isFormatted
          ? JSON.stringify(data, null, 2)
          : JSON.stringify(data)

        this.rawJsonStr = str

        // 简单的 JSON 语法高亮
        return this.highlightJson(str)
      } catch {
        return '<span style="color:#e74c3c">JSON 解析错误</span>'
      }
    }
  },
  watch: {
    currentFrameIndex() {
      this.autoScrollTop()
    }
  },
  methods: {
    /** JSON 语法高亮 */
    highlightJson(str) {
      // 转义 HTML
      let html = str
        .replace(/&/g, '&amp;')
        .replace(/</g, '&lt;')
        .replace(/>/g, '&gt;')

      // 高亮 key（双引号包围的字段名）
      html = html.replace(
        /"([^"\\]*(\\.[^"\\]*)*)":/g,
        '<span style="color:#fff">"$1"</span>:'
      )

      // 高亮字符串值
      html = html.replace(
        /:(\s*)"([^"\\]*(\\.[^"\\]*)*)"/g,
        ': <span style="color:#98c379">"$2"</span>'
      )

      // 高亮数字
      html = html.replace(
        /:(\s*)(-?\d+\.?\d*)/g,
        ': <span style="color:#e5c07b">$2</span>'
      )

      // 高亮布尔值/null
      html = html.replace(
        /:(\s*)(true|false|null)/g,
        ': <span style="color:#c678dd">$1</span>'
      )

      return html
    },

    /** 复制 JSON 到剪贴板 */
    async copyJson() {
      if (!this.rawJsonStr) return
      try {
        await navigator.clipboard.writeText(this.rawJsonStr)
        this.copyBtnText = '已复制'
        setTimeout(() => {
          this.copyBtnText = '复制'
        }, 1500)
      } catch {
        // fallback
        const textarea = document.createElement('textarea')
        textarea.value = this.rawJsonStr
        document.body.appendChild(textarea)
        textarea.select()
        document.execCommand('copy')
        document.body.removeChild(textarea)
        this.copyBtnText = '已复制'
        setTimeout(() => {
          this.copyBtnText = '复制'
        }, 1500)
      }
    },

    /** 切换格式化/压缩 */
    formatJson() {
      this.isFormatted = !this.isFormatted
    },

    /** 自动滚动到顶部（跟随帧切换） */
    autoScrollTop: debounce(function () {
      if (this.$refs.jsonContent) {
        this.$refs.jsonContent.scrollTop = 0
      }
    }, 50)
  }
}
</script>

<style scoped>
.json-panel-container {
  flex: 1;
  display: flex;
  flex-direction: column;
  overflow: hidden;
  background: #1e1e2e;
}

.json-toolbar {
  flex-shrink: 0;
  padding: 4px 8px;
  display: flex;
  gap: 6px;
  border-bottom: 1px solid #333;
}

.json-toolbar .el-button {
  font-size: 11px;
  padding: 4px 8px;
}

.json-content {
  flex: 1;
  overflow: auto;
  padding: 8px 12px;
}

.json-content::-webkit-scrollbar {
  width: 4px;
}

.json-content::-webkit-scrollbar-thumb {
  background: #555;
  border-radius: 2px;
}

.json-pre {
  margin: 0;
  font-family: 'Consolas', 'Courier New', monospace;
  font-size: 12px;
  line-height: 1.6;
  color: #abb2bf;
  white-space: pre;
  word-wrap: normal;
}
</style>
