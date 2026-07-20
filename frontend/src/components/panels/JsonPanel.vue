<template>
  <div class="json-panel-container">
    <div class="json-toolbar">
      <el-button size="mini" @click="copyJson">{{ copyBtnText }}</el-button>
      <el-popover
        placement="bottom"
        trigger="click"
        v-model="popoverVisible"
        :width="220"
      >
        <div class="label-selector">
          <div
            v-for="col in dataColumns"
            :key="col"
            class="label-option"
            :class="{ active: selectedLabels.includes(col) }"
            @click="toggleLabel(col)"
          >
            <span class="label-check">{{ selectedLabels.includes(col) ? '✓' : '' }}</span>
            <span>{{ col }}</span>
          </div>
          <div v-if="!dataColumns.length" class="label-empty">暂无可用列</div>
        </div>
        <el-button slot="reference" size="mini">添加</el-button>
      </el-popover>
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
    <div v-if="selectedLabels.length" class="labels-bar">
      <span class="labels-bar-title">Labels:</span>
      <el-tag
        v-for="label in selectedLabels"
        :key="label"
        closable
        size="small"
        @close="removeLabel(label)"
      >
        {{ label }}
      </el-tag>
    </div>
  </div>
</template>

<script>
import VueJsonPretty from 'vue-json-pretty'
import 'vue-json-pretty/lib/styles.css'
import { mapState } from 'vuex'
import { debounce } from '@/utils'
import { getEpisodeFrames } from '@/store/cache/datasetCache'

export default {
  name: 'JsonPanel',
  components: { VueJsonPretty },
  data() {
    return {
      copyBtnText: '复制',
      popoverVisible: false,
      selectedLabels: []
    }
  },
  computed: {
    ...mapState('player', ['currentFrameIndex', 'totalFrames']),
    ...mapState('dataset', ['currentEpisodeId', 'dataColumns']),
    frames() {
      if (this.currentEpisodeId === null) return []
      return getEpisodeFrames(this.currentEpisodeId) || []
    },
    currentFrameData() {
      const frames = this.frames
      if (!frames.length || !this.selectedLabels.length) return null
      const rawFrame = frames[this.currentFrameIndex]
      if (!rawFrame) return null
      return Object.fromEntries(
        this.selectedLabels.map(k => [k, rawFrame[k]])
      )
    }
  },
  watch: {
    currentFrameIndex() {
      this.autoScrollTop()
    }
  },
  methods: {
    toggleLabel(col) {
      const idx = this.selectedLabels.indexOf(col)
      if (idx > -1) {
        this.selectedLabels.splice(idx, 1)
      } else {
        this.selectedLabels.push(col)
      }
    },
    removeLabel(label) {
      const idx = this.selectedLabels.indexOf(label)
      if (idx > -1) {
        this.selectedLabels.splice(idx, 1)
      }
    },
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

.labels-bar {
  flex-shrink: 0;
  padding: 6px 8px;
  display: flex;
  flex-wrap: wrap;
  gap: 4px;
  align-items: center;
  border-top: 1px solid #e4e7ed;
  background: #fafafa;
}

.labels-bar-title {
  font-size: 11px;
  color: #666;
  margin-right: 4px;
  white-space: nowrap;
}

.labels-bar .el-tag {
  max-width: 180px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  font-size: 11px;
}

.label-selector {
  max-height: 240px;
  overflow-y: auto;
}

.label-option {
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 6px 8px;
  cursor: pointer;
  font-size: 12px;
  border-radius: 4px;
  transition: background 0.15s;
}

.label-option:hover {
  background: #f0f5ff;
}

.label-option.active {
  color: #409eff;
  font-weight: 500;
}

.label-check {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 16px;
  height: 16px;
  border: 1px solid #dcdfe6;
  border-radius: 3px;
  font-size: 11px;
  color: #fff;
  background: #fff;
  flex-shrink: 0;
  transition: all 0.15s;
}

.label-option.active .label-check {
  background: #409eff;
  border-color: #409eff;
  color: #fff;
}

.label-empty {
  color: #999;
  font-size: 12px;
  text-align: center;
  padding: 20px 0;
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
