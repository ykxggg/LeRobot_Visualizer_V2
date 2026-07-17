// ============================================================
// Vuex Store 根实例 - 整合各模块
// ============================================================
import Vue from 'vue'
import Vuex from 'vuex'
import player from './modules/player'
import dataset from './modules/dataset'
import layout from './modules/layout'

Vue.use(Vuex)

export default new Vuex.Store({
  modules: {
    player,
    dataset,
    layout
  },
  // 全局严格模式（开发环境）
  strict: process.env.NODE_ENV !== 'production'
})
