// ============================================================
// 播放器状态模块 - 统一管理播放进度、帧同步
// ============================================================
import { DEFAULT_FPS, DEFAULT_SPEED, PLAYBACK_STORAGE_KEY } from '@/constants'
import { loadFromStorage, saveToStorage } from '@/utils'

const state = {
  /** 当前帧索引 */
  currentFrameIndex: 0,
  /** 总帧数 */
  totalFrames: 383,
  /** 帧率 */
  fps: DEFAULT_FPS,
  /** 是否正在播放 */
  isPlaying: false,
  /** 播放倍速 */
  speed: DEFAULT_SPEED,
  /** 播放定时器 ID */
  playTimer: null,
  /** 当前相机视角 */
  currentCamera: 'up',
  /** 当前选中相机标签 */
  activeCameraTab: 'up',
  /** 帧图片缓存 { [frameIndex]: { up: base64, side: base64 } } */
  frameCache: {}
}

const getters = {
  /** 当前播放时间（秒） */
  currentTime: (state) => {
    if (state.fps <= 0) return 0
    return state.currentFrameIndex / state.fps
  },
  /** 总时长（秒） */
  totalTime: (state) => {
    if (state.fps <= 0) return 0
    return state.totalFrames / state.fps
  },
  /** 播放进度百分比 0-100 */
  progressPercent: (state, getters) => {
    if (state.totalFrames <= 0) return 0
    return (state.currentFrameIndex / state.totalFrames) * 100
  },
  /** 当前帧缓存是否就绪 */
  hasCache: (state) => (frameIndex, camera) => {
    return !!(state.frameCache[frameIndex] && state.frameCache[frameIndex][camera])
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
  SET_PLAY_TIMER(state, timer) {
    state.playTimer = timer
  },
  SET_ACTIVE_CAMERA_TAB(state, tab) {
    state.activeCameraTab = tab
  },
  CACHE_FRAME(state, { frameIndex, camera, data }) {
    if (!state.frameCache[frameIndex]) {
      state.frameCache[frameIndex] = {}
    }
    state.frameCache[frameIndex][camera] = data
    // 限制缓存数量，防止内存溢出
    const keys = Object.keys(state.frameCache)
    if (keys.length > 500) {
      const oldest = keys.slice(0, 100)
      oldest.forEach((k) => delete state.frameCache[k])
    }
  },
  CLEAR_CACHE(state) {
    state.frameCache = {}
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
  /**
   * 跳转到指定帧 - 全局帧同步入口
   * 所有视图均通过此 action 切换帧
   */
  seekToFrame({ commit, state, dispatch }, frameIndex) {
    commit('SET_CURRENT_FRAME', frameIndex)
    dispatch('savePlaybackState')
  },

  /**
   * 开始播放
   */
  startPlayback({ commit, state, dispatch }) {
    if (state.isPlaying) return
    if (state.currentFrameIndex >= state.totalFrames - 1) {
      commit('SET_CURRENT_FRAME', 0)
    }
    commit('SET_PLAYING', true)

    const tick = () => {
      const nextIndex = state.currentFrameIndex + 1
      if (nextIndex >= state.totalFrames) {
        dispatch('stopPlayback')
        return
      }
      commit('SET_CURRENT_FRAME', nextIndex)
      dispatch('savePlaybackState')
    }

    const interval = 1000 / (state.fps * state.speed)
    const timer = setInterval(tick, interval)
    commit('SET_PLAY_TIMER', timer)
  },

  /**
   * 暂停播放
   */
  pausePlayback({ commit, state }) {
    if (state.playTimer) {
      clearInterval(state.playTimer)
      commit('SET_PLAY_TIMER', null)
    }
    commit('SET_PLAYING', false)
  },

  /**
   * 停止播放（重置到开头）
   */
  stopPlayback({ dispatch }) {
    dispatch('pausePlayback')
    dispatch('seekToFrame', 0)
  },

  /**
   * 切换播放/暂停
   */
  togglePlayback({ state, dispatch }) {
    if (state.isPlaying) {
      dispatch('pausePlayback')
    } else {
      dispatch('startPlayback')
    }
  },

  /**
   * 设置播放倍速 - 需要重启播放器
   */
  setPlaybackSpeed({ commit, state, dispatch }, speed) {
    commit('SET_SPEED', speed)
    if (state.isPlaying) {
      dispatch('pausePlayback')
      dispatch('startPlayback')
    }
    dispatch('savePlaybackState')
  },

  /**
   * 切换相机视角
   */
  switchCamera({ commit }, camera) {
    commit('SET_ACTIVE_CAMERA_TAB', camera)
  },

  /**
   * 缓存帧图片
   */
  cacheFrameImage({ commit }, payload) {
    commit('CACHE_FRAME', payload)
  },

  /**
   * 保存播放状态到 localStorage
   */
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
