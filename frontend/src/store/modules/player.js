// ============================================================
// 播放器状态模块 - 统一管理播放进度、帧同步
// ============================================================
import { DEFAULT_FPS, DEFAULT_SPEED, PLAYBACK_STORAGE_KEY } from '@/constants'
import { loadFromStorage, saveToStorage } from '@/utils'

const state = {
  currentFrameIndex: 0,
  totalFrames: 383,
  fps: DEFAULT_FPS,
  isPlaying: false,
  speed: DEFAULT_SPEED,
  activeCameraTab: 'up',
  videoTime: 0
}

const getters = {
  currentTime: (state) => {
    if (state.fps <= 0) return 0
    return state.currentFrameIndex / state.fps
  },
  totalTime: (state) => {
    if (state.fps <= 0) return 0
    return state.totalFrames / state.fps
  },
  progressPercent: (state, getters) => {
    if (state.totalFrames <= 0) return 0
    return (state.currentFrameIndex / state.totalFrames) * 100
  }
}

const mutations = {
  SET_CURRENT_FRAME(state, index) {
    state.currentFrameIndex = Math.max(0, Math.min(index, state.totalFrames - 1))
  },
  SET_TOTAL_FRAMES(state, total) {
    state.totalFrames = total
  },
  SET_FPS(state, fps) {
    state.fps = fps
  },
  SET_PLAYING(state, playing) {
    state.isPlaying = playing
  },
  SET_SPEED(state, speed) {
    state.speed = speed
  },
  SET_ACTIVE_CAMERA_TAB(state, tab) {
    state.activeCameraTab = tab
  },
  SET_VIDEO_TIME(state, time) {
    state.videoTime = time
  },
  RESTORE_PLAYBACK_STATE(state, savedState) {
    if (savedState) {
      state.currentFrameIndex = savedState.currentFrameIndex || 0
      state.speed = savedState.speed || DEFAULT_SPEED
      state.activeCameraTab = savedState.activeCameraTab || 'up'
    }
  }
}

const actions = {
  seekToFrame({ commit, state, dispatch }, frameIndex) {
    commit('SET_CURRENT_FRAME', frameIndex)
    dispatch('savePlaybackState')
  },

  seekToTime({ commit, state, dispatch }, timeSeconds) {
    const frameIndex = Math.round(timeSeconds * state.fps)
    const clampedIndex = Math.max(0, Math.min(frameIndex, state.totalFrames - 1))
    commit('SET_CURRENT_FRAME', clampedIndex)
    commit('SET_VIDEO_TIME', timeSeconds)
    dispatch('savePlaybackState')
  },

  startPlayback({ commit, state }) {
    if (state.isPlaying) return
    if (state.currentFrameIndex >= state.totalFrames - 1) {
      commit('SET_CURRENT_FRAME', 0)
    }
    commit('SET_PLAYING', true)
  },

  pausePlayback({ commit }) {
    commit('SET_PLAYING', false)
  },

  stopPlayback({ commit }) {
    commit('SET_PLAYING', false)
    commit('SET_CURRENT_FRAME', 0)
  },

  togglePlayback({ state, dispatch }) {
    if (state.isPlaying) {
      dispatch('pausePlayback')
    } else {
      dispatch('startPlayback')
    }
  },

  setPlaybackSpeed({ commit, dispatch }, speed) {
    commit('SET_SPEED', speed)
    dispatch('savePlaybackState')
  },

  switchCamera({ commit }, camera) {
    commit('SET_ACTIVE_CAMERA_TAB', camera)
  },

  savePlaybackState({ state }) {
    saveToStorage(PLAYBACK_STORAGE_KEY, {
      currentFrameIndex: state.currentFrameIndex,
      speed: state.speed,
      activeCameraTab: state.activeCameraTab
    })
  },

  /**
   * 从 localStorage 恢复播放状态
   */
  restorePlaybackState({ commit }) {
    const savedState = loadFromStorage(PLAYBACK_STORAGE_KEY, null)
    if (savedState) {
      commit('RESTORE_PLAYBACK_STATE', savedState)
    }
  }
}

export default {
  namespaced: true,
  state,
  getters,
  mutations,
  actions
}
