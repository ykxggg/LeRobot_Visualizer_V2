<template>
  <div class="json-panel-container">
    <div class="json-toolbar">
      <el-button size="mini" @click="copyJson">{{ copyBtnText }}</el-button>
    </div>
    <div class="json-content" ref="jsonContent">
      <vue-json-pretty
        v-if="currentFrameData"
        :data="currentFrameData"
        :deep="3"
        :show-line="false"
        :show-double-quotes="false"
        :show-length="true"
        :show-icon="true"
      />
      <div v-else class="json-empty">暂无帧数据</div>
    </div>
  </div>
</template>

<script>
import VueJsonPretty from 'vue-json-pretty'
import 'vue-json-pretty/lib/styles.css'
import { mapState } from 'vuex'
import { debounce } from '@/utils'

export default {
  name: 'JsonPanel',
  components: { VueJsonPretty },
  data() {
    return {
      copyBtnText: '复制'
    }
  },
  computed: {
    ...mapState('player', ['currentFrameIndex', 'totalFrames']),
    ...mapState('dataset', ['frames']),
    currentFrameData() {
      if (!this.frames?.length) return null
      return this.frames[this.currentFrameIndex] || null
    }
  },
  watch: {
    currentFrameIndex() {
      this.autoScrollTop()
    }
  },
  methods: {
    async copyJson() {
      const data = this.currentFrameData
      if (!data) return
      const text = JSON.stringify(data, null, 2)
      try {
        await navigator.clipboard.writeText(text)
      } catch {
        const textarea = document.createElement('textarea')
        textarea.value = text
        document.body.appendChild(textarea)
        textarea.select()
        document.execCommand('copy')
        document.body.removeChild(textarea)
      }
      this.copyBtnText = '已复制'
      setTimeout(() => { this.copyBtnText = '复制' }, 1500)
    },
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
  background: #fff;
}

.json-toolbar {
  flex-shrink: 0;
  padding: 4px 8px;
  display: flex;
  gap: 6px;
  border-bottom: 1px solid #e4e7ed;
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

.json-empty {
  color: #999;
  font-size: 12px;
  text-align: center;
  padding-top: 40px;
}

/* vue-json-pretty 浅色主题覆盖 */
.json-content .vjs-tree {
  font-family: 'Consolas', 'Courier New', monospace;
  font-size: 12px;
  line-height: 1.8;
}

.json-content .vjs-value-string {
  color: #690;
}

.json-content .vjs-value-number {
  color: #905;
}

.json-content .vjs-value-boolean {
  color: #07a;
}

.json-content .vjs-value-null {
  color: #07a;
}

.json-content .vjs-key {
  color: #d73a49;
}

.json-content .vjs-brackets {
  color: #333;
}

.json-content .vjs-comma {
  color: #333;
}

.json-content .vjs-colon {
  color: #333;
}

.json-content .vjs-node-length {
  color: #999;
  font-size: 11px;
}

.json-content .vjs-toggel {
  color: #666;
  font-size: 14px;
  user-select: none;
}
</style>
