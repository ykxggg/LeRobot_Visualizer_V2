// ============================================================
// 布局状态模块 - 面板折叠、分隔条尺寸持久化
// ============================================================
import { LAYOUT_STORAGE_KEY } from '@/constants'
import { loadFromStorage, saveToStorage } from '@/utils'

const state = {
  /** 左右分割 - 左侧面板宽度比例 (0-100) */
  leftPanelPercent: 20,
  /** 上下分割 - 右上方面板高度比例 (0-100) */
  topPanelPercent: 50,
  /** 左右分割 - 右下面板宽度比例 (0-100) */
  bottomRightPanelPercent: 50,
  /** 左侧面板是否折叠 */
  leftCollapsed: false,
  /** 右上面板是否折叠 */
  topCollapsed: false,
  /** 左下面板是否折叠 */
  bottomLeftCollapsed: false,
  /** 右下面板是否折叠 */
  bottomRightCollapsed: false
}

const mutations = {
  SET_LEFT_PANEL_PERCENT(state, percent) {
    state.leftPanelPercent = percent
  },
  SET_TOP_PANEL_PERCENT(state, percent) {
    state.topPanelPercent = percent
  },
  SET_BOTTOM_RIGHT_PANEL_PERCENT(state, percent) {
    state.bottomRightPanelPercent = percent
  },
  TOGGLE_LEFT_COLLAPSED(state) {
    state.leftCollapsed = !state.leftCollapsed
  },
  TOGGLE_TOP_COLLAPSED(state) {
    state.topCollapsed = !state.topCollapsed
  },
  TOGGLE_BOTTOM_LEFT_COLLAPSED(state) {
    state.bottomLeftCollapsed = !state.bottomLeftCollapsed
  },
  TOGGLE_BOTTOM_RIGHT_COLLAPSED(state) {
    state.bottomRightCollapsed = !state.bottomRightCollapsed
  },
  RESTORE_LAYOUT(state, saved) {
    if (saved) {
      Object.assign(state, saved)
    }
  }
}

const actions = {
  /**
   * 保存布局尺寸到 localStorage
   */
  saveLayout({ state }) {
    saveToStorage(LAYOUT_STORAGE_KEY, {
      leftPanelPercent: state.leftPanelPercent,
      topPanelPercent: state.topPanelPercent,
      bottomRightPanelPercent: state.bottomRightPanelPercent
    })
  },

  /**
   * 从 localStorage 恢复布局尺寸
   */
  restoreLayout({ commit }) {
    const saved = loadFromStorage(LAYOUT_STORAGE_KEY, null)
    if (saved) {
      commit('RESTORE_LAYOUT', saved)
    }
  }
}

export default {
  namespaced: true,
  state,
  mutations,
  actions
}
