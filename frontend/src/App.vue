<template>
  <div id="app">
    <!-- 顶部导航栏 -->
    <div class="app-header">
      <div class="header-browser-bar">
        <div class="browser-dots">
          <span class="dot red"></span>
          <span class="dot yellow"></span>
          <span class="dot green"></span>
        </div>
        <div class="browser-url">
          <span class="url-icon">🔒</span>
          <span>svla_so101_pickplace</span>
        </div>
        <div class="browser-spacer"></div>
      </div>
    </div>
    <!-- 标签页切换栏 -->
    <div class="app-tabs">
      <el-tabs v-model="activeTab" @tab-click="onTabClick">
        <el-tab-pane label="visualizer" name="visualizer" />
        <el-tab-pane label="validator" name="validator" />
      </el-tabs>
    </div>
    <!-- 主体内容 -->
    <AppLayout v-if="activeTab === 'visualizer'" />
    <ValidatorView v-else />
  </div>
</template>

<script>
import AppLayout from './components/layout/AppLayout.vue'
import ValidatorView from './components/validator/ValidatorView.vue'

export default {
  name: 'App',
  components: { AppLayout, ValidatorView },
  data() {
    return {
      activeTab: 'visualizer'
    }
  },
  methods: {
    onTabClick() {
      // 预留：切换标签时的逻辑
    }
  },
  created() {
    // 应用启动时：恢复布局和播放状态
    this.$store.dispatch('layout/restoreLayout')
    this.$store.dispatch('player/restorePlaybackState')
    // 加载 episode 列表
    this.$store.dispatch('dataset/loadEpisodes')
  }
}
</script>

<style>
/* ============================================================
   全局样式 - 覆盖 Element UI 默认样式
   ============================================================ */
* {
  margin: 0;
  padding: 0;
  box-sizing: border-box;
}

html, body {
  height: 100%;
  overflow: hidden;
  font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto,
    'Helvetica Neue', Arial, sans-serif;
  background-color: #f0f2f5;
  color: #333;
  font-size: 14px;
}

#app {
  height: 100vh;
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

/* 顶部浏览器导航栏 */
.app-header {
  flex-shrink: 0;
  height: 40px;
  background: #2c2c2c;
  display: flex;
  align-items: center;
  padding: 0 12px;
  user-select: none;
}

.header-browser-bar {
  display: flex;
  align-items: center;
  width: 100%;
  gap: 12px;
}

.browser-dots {
  display: flex;
  gap: 6px;
}

.dot {
  width: 12px;
  height: 12px;
  border-radius: 50%;
  display: inline-block;
}

.dot.red { background: #ff5f56; }
.dot.yellow { background: #ffbd2e; }
.dot.green { background: #27c93f; }

.browser-url {
  flex: 1;
  max-width: 500px;
  background: #1c1c1c;
  border-radius: 6px;
  padding: 4px 12px;
  color: #aaa;
  font-size: 13px;
  font-family: monospace;
  display: flex;
  align-items: center;
  gap: 6px;
}

.url-icon {
  font-size: 11px;
}

.browser-spacer {
  flex: 1;
}

/* 标签页切换栏 */
.app-tabs {
  flex-shrink: 0;
  background: #fff;
  border-bottom: 1px solid #e4e7ed;
  padding: 0 12px;
}

.app-tabs .el-tabs__header {
  margin: 0 !important;
}

.app-tabs .el-tabs__item {
  height: 36px !important;
  line-height: 36px !important;
  font-size: 13px !important;
  padding: 0 16px !important;
}

/* Element UI 全局微调 */
.el-tabs__header {
  margin: 0 !important;
}

.el-tabs__nav-wrap::after {
  display: none !important;
}

.el-tabs__item {
  height: 32px !important;
  line-height: 32px !important;
  font-size: 12px !important;
  padding: 0 12px !important;
}
</style>
