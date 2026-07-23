<template>
  <div class="app-layout">
    <div class="split-container">
      <!-- ===== 左右 Splitter: 左侧列表 | 右侧区域 ===== -->
      <div class="split-horizontal">
        <!-- 左侧：Episodes -->
        <div class="panel-left" :style="{ width: leftWidth, display: leftCollapsed ? 'none' : 'flex' }">
          <div class="panel-header">
            <span class="panel-title">Episodes</span>
          </div>
          <EpisodeList />
        </div>

        <!-- 拖拽分隔条 -->
        <div
          v-show="!leftCollapsed"
          class="splitter-bar splitter-v"
          @mousedown="startResizeHorizontal"
        ></div>

        <!-- 右侧：右上 + 右下的上下布局 -->
        <div class="panel-right" :style="{ width: leftCollapsed ? '100%' : `calc(100% - ${leftWidth})` }">
          <!-- 右上：相机视图 -->
          <div class="panel-top" :style="{ height: topCollapsed ? '40px' : topHeight }">
            <div class="panel-header">
              <span class="panel-title">相机视图</span>
              <el-button size="mini" :icon="topCollapsed ? 'el-icon-arrow-down' : 'el-icon-arrow-up'" circle @click="toggleTop" />
            </div>
            <CameraView v-show="!topCollapsed" />
          </div>

          <!-- 拖拽分隔条 -->
          <div
            v-show="!topCollapsed"
            class="splitter-bar splitter-h"
            @mousedown="startResizeVertical"
          ></div>

          <!-- 右下：折线图 + JSON 的左右布局 -->
          <div class="panel-bottom" :style="{ height: topCollapsed ? '100%' : `calc(100% - ${topHeight})` }">
            <div class="split-horizontal" style="height: 100%">
              <!-- 左下面板：3D 手部追踪 + MANO 手部模型 -->
              <div class="panel-bottom-left" :style="{ width: bottomRightCollapsed ? '100%' : bottomRightLeftWidth }">
                <div class="panel-chart" style="flex: 1; overflow: hidden;">
                  <div class="panel-header">
                    <span class="panel-title">3D 手部追踪</span>
                  </div>
                  <HandTrackChart />
                </div>

                <div class="splitter-bar splitter-h"></div>

                <div class="panel-chart" style="flex: 1; overflow: hidden;">
                  <div class="panel-header">
                    <span class="panel-title">MANO 手部模型</span>
                    <el-button size="mini" icon="el-icon-s-fold" circle @click="toggleBottomRight" />
                  </div>
                  <ManChart />
                </div>
              </div>

              <!-- 拖拽分隔条 -->
              <div
                v-show="!bottomRightCollapsed"
                class="splitter-bar splitter-v"
                @mousedown="startResizeBottom"
              ></div>

              <!-- 右下面板：X-Z 平面投影 + 原始消息 -->
              <div
                class="panel-json"
                :style="{ width: bottomRightCollapsed ? '0px' : bottomRightRightWidth, display: bottomRightCollapsed ? 'none' : 'flex' }"
              >
                <div class="panel-chart" style="flex: 1; overflow: hidden; border-right: none;">
                  <div class="panel-header">
                    <span class="panel-title">2D X-Y 投影手部追踪</span>
                  </div>
                  <HandTrack2DChart />
                </div>
                <div class="splitter-bar splitter-h"></div>
                <div style="flex: 1; display: flex; flex-direction: column; overflow: hidden;">
                  <div class="panel-header">
                    <span class="panel-title">原始消息</span>
                    <el-button size="mini" icon="el-icon-s-unfold" circle @click="toggleBottomRight" />
                  </div>
                  <JsonPanel />
                </div>
              </div>
            </div>
          </div>

          <!-- 底部播放控制栏 -->
          <PlaybackControls />
        </div>
      </div>
    </div>
  </div>
</template>

<script>
import EpisodeList from '@/components/episode/EpisodeList.vue'
import CameraView from '@/components/player/CameraView.vue'
import HandTrackChart from '@/components/charts/HandTrackChart.vue'
import HandTrack2DChart from '@/components/charts/HandTrack2DChart.vue'
import ManChart from '@/components/charts/ManChart.vue'
import JsonPanel from '@/components/panels/JsonPanel.vue'
import PlaybackControls from '@/components/player/PlaybackControls.vue'
import { mapState, mapMutations, mapActions } from 'vuex'

export default {
  name: 'AppLayout',
  components: {
    EpisodeList,
    CameraView,
    HandTrackChart,
    HandTrack2DChart,
    ManChart,
    JsonPanel,
    PlaybackControls
  },
  data() {
    return {
      isResizingH: false,
      isResizingV: false,
      isResizingB: false
    }
  },
  computed: {
    ...mapState('layout', [
      'leftPanelPercent',
      'topPanelPercent',
      'bottomRightPanelPercent',
      'leftCollapsed',
      'topCollapsed',
      'bottomLeftCollapsed',
      'bottomRightCollapsed'
    ]),
    leftWidth() {
      return this.leftCollapsed ? '0px' : `${this.leftPanelPercent}%`
    },
    topHeight() {
      return this.topCollapsed ? '40px' : `${this.topPanelPercent}%`
    },
    bottomRightLeftWidth() {
      return `${this.bottomRightPanelPercent}%`
    },
    bottomRightRightWidth() {
      return `${100 - this.bottomRightPanelPercent}%`
    }
  },
  methods: {
    ...mapMutations('layout', [
      'TOGGLE_LEFT_COLLAPSED',
      'TOGGLE_TOP_COLLAPSED',
      'TOGGLE_BOTTOM_LEFT_COLLAPSED',
      'TOGGLE_BOTTOM_RIGHT_COLLAPSED',
      'SET_LEFT_PANEL_PERCENT',
      'SET_TOP_PANEL_PERCENT',
      'SET_BOTTOM_RIGHT_PANEL_PERCENT'
    ]),
    ...mapActions('layout', ['saveLayout']),
    toggleLeft() {
      this.TOGGLE_LEFT_COLLAPSED()
    },
    toggleTop() {
      this.TOGGLE_TOP_COLLAPSED()
    },
    toggleBottomRight() {
      this.TOGGLE_BOTTOM_RIGHT_COLLAPSED()
    },
    // ===== 水平拖拽（左侧面板） =====
    startResizeHorizontal(e) {
      this.isResizingH = true
      const startX = e.clientX
      const container = this.$el.querySelector('.split-container')
      const startPercent = this.leftPanelPercent

      const onMove = (ev) => {
        if (!this.isResizingH) return
        const delta = ev.clientX - startX
        const totalWidth = container.offsetWidth
        let newPercent = startPercent + (delta / totalWidth) * 100
        newPercent = Math.max(10, Math.min(40, newPercent))
        this.SET_LEFT_PANEL_PERCENT(Math.round(newPercent))
      }

      const onUp = () => {
        this.isResizingH = false
        this.saveLayout()
        document.removeEventListener('mousemove', onMove)
        document.removeEventListener('mouseup', onUp)
      }

      document.addEventListener('mousemove', onMove)
      document.addEventListener('mouseup', onUp)
    },
    // ===== 垂直拖拽（右上/下区域） =====
    startResizeVertical(e) {
      this.isResizingV = true
      const startY = e.clientY
      const container = this.$el.querySelector('.split-container')
      const startPercent = this.topPanelPercent

      const onMove = (ev) => {
        if (!this.isResizingV) return
        const delta = ev.clientY - startY
        const totalHeight = container.offsetHeight
        let newPercent = startPercent + (delta / totalHeight) * 100
        newPercent = Math.max(15, Math.min(70, newPercent))
        this.SET_TOP_PANEL_PERCENT(Math.round(newPercent))
      }

      const onUp = () => {
        this.isResizingV = false
        this.saveLayout()
        document.removeEventListener('mousemove', onMove)
        document.removeEventListener('mouseup', onUp)
      }

      document.addEventListener('mousemove', onMove)
      document.addEventListener('mouseup', onUp)
    },
    // ===== 底部水平拖拽（图表/JSON） =====
    startResizeBottom(e) {
      this.isResizingB = true
      const startX = e.clientX
      const container = this.$el.querySelector('.split-container')
      const startPercent = this.bottomRightPanelPercent

      const onMove = (ev) => {
        if (!this.isResizingB) return
        const delta = ev.clientX - startX
        const totalWidth = container.offsetWidth
        let newPercent = startPercent + (delta / totalWidth) * 100
        newPercent = Math.max(20, Math.min(80, newPercent))
        this.SET_BOTTOM_RIGHT_PANEL_PERCENT(Math.round(newPercent))
      }

      const onUp = () => {
        this.isResizingB = false
        this.saveLayout()
        document.removeEventListener('mousemove', onMove)
        document.removeEventListener('mouseup', onUp)
      }

      document.addEventListener('mousemove', onMove)
      document.addEventListener('mouseup', onUp)
    }
  },
  destroyed() {
    this.$store.dispatch('player/pausePlayback')
  }
}
</script>

<style scoped>
/* ============================================================
   布局容器样式
   ============================================================ */
.app-layout {
  flex: 1;
  display: flex;
  flex-direction: column;
  overflow: hidden;
  background: #f0f2f5;
}

.split-container {
  flex: 1;
  display: flex;
  flex-direction: column;
  overflow: hidden;
  position: relative;
}

.split-horizontal {
  display: flex;
  flex-direction: row;
  flex: 1;
  overflow: hidden;
}

/* 面板通用样式 */
.panel-left,
.panel-right,
.panel-top,
.panel-bottom,
.panel-chart,
.panel-json {
  display: flex;
  flex-direction: column;
  overflow: hidden;
  background: #fff;
  position: relative;
}

.panel-left {
  border-right: 1px solid #e4e7ed;
  min-width: 180px;
}

.panel-right {
  flex: 1;
  display: flex;
  flex-direction: column;
}

.panel-top {
  border-bottom: 1px solid #e4e7ed;
  flex-shrink: 0;
}

.panel-bottom {
  flex: 1;
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

.panel-bottom-left {
  display: flex;
  flex-direction: column;
  flex-shrink: 0;
  overflow: hidden;
}

.panel-chart {
  border-right: 1px solid #e4e7ed;
  flex-shrink: 0;
}

.panel-json {
  flex: 1;
  min-width: 200px;
}

/* 面板头部 */
.panel-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 4px 8px;
  background: #fafafa;
  border-bottom: 1px solid #e4e7ed;
  flex-shrink: 0;
}

.panel-title {
  font-size: 13px;
  font-weight: 600;
  color: #333;
}

/* 拖拽分隔条 */
.splitter-bar {
  flex-shrink: 0;
  background: #e4e7ed;
  z-index: 10;
  transition: background 0.15s;
}

.splitter-bar:hover {
  background: #409EFF;
}

.splitter-v {
  width: 4px;
  cursor: col-resize;
}

.splitter-h {
  height: 4px;
  cursor: row-resize;
}

/* 底部播放控制栏占位容器 - PlaybackControls 组件会通过 fixed 或 absolute 定位 */
.panel-right {
  position: relative;
  padding-bottom: 56px; /* 为底部控制栏留出空间 */
}
</style>
