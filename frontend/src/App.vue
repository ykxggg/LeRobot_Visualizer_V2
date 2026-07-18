<template>
  <div id="app">
    <!-- 顶部导航栏 -->
    <div class="top-navbar">
      <div class="nav-left">
        <button class="nav-btn icon-btn" title="首页">
          <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="#888" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
            <path d="M3 12l2-2m0 0l7-7 7 7M5 10v10a1 1 0 001 1h3m10-11l2 2m-2-2v10a1 1 0 01-1 1h-3m-6 0a1 1 0 001-1v-4a1 1 0 011-1h2a1 1 0 011 1v4a1 1 0 001 1m-6 0h6"/>
          </svg>
        </button>
        <button class="nav-btn">
          <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="#888" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
            <path d="M22 19a2 2 0 01-2 2H4a2 2 0 01-2-2V5a2 2 0 012-2h5l2 3h9a2 2 0 012 2z"/>
          </svg>
          <span>浏览</span>
        </button>
        <button class="nav-btn">
          <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="#888" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
            <path d="M21 15v4a2 2 0 01-2 2H5a2 2 0 01-2-2v-4"/>
            <polyline points="7 10 12 15 17 10"/>
            <line x1="12" y1="15" x2="12" y2="3"/>
          </svg>
          <span>导出</span>
        </button>
        <button class="nav-btn warn-btn">
          <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="#e6a23c" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
            <path d="M10.29 3.86L1.82 18a2 2 0 001.71 3h16.94a2 2 0 001.71-3L13.71 3.86a2 2 0 00-3.42 0z"/>
            <line x1="12" y1="9" x2="12" y2="13"/>
            <line x1="12" y1="17" x2="12.01" y2="17"/>
          </svg>
          <span>检查</span>
        </button>
      </div>
      <div class="nav-center">
        <span class="nav-title">DualPiper Pulling</span>
      </div>
      <div class="nav-right"></div>
    </div>
    <!-- 主体内容 -->
    <AppLayout />
  </div>
</template>

<script>
import AppLayout from './components/layout/AppLayout.vue'

export default {
  name: 'App',
  components: { AppLayout },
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



/* 顶部导航栏 */
.top-navbar {
  flex-shrink: 0;
  height: 48px;
  background: #fff;
  display: flex;
  align-items: center;
  padding: 0 16px;
  user-select: none;
  border-bottom: 1px solid #e8e8e8;
}

.nav-left {
  display: flex;
  align-items: center;
  gap: 4px;
  flex-shrink: 0;
}

.nav-btn {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  height: 32px;
  padding: 0 10px;
  border: none;
  background: transparent;
  border-radius: 6px;
  cursor: pointer;
  font-size: 13px;
  color: #555;
  transition: background 0.15s;
  outline: none;
  font-family: inherit;
}

.nav-btn:hover {
  background: #f2f2f2;
}

.nav-btn svg {
  flex-shrink: 0;
}

.icon-btn {
  padding: 0 8px;
}

.warn-btn {
  color: #e6a23c;
}

.warn-btn:hover {
  background: #fdf6ec;
}

.nav-center {
  flex: 1;
  display: flex;
  align-items: center;
  justify-content: center;
}

.nav-title {
  font-size: 17px;
  font-weight: 700;
  color: #1a1a1a;
  letter-spacing: 0.5px;
}

.nav-right {
  flex-shrink: 0;
  width: 160px;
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
