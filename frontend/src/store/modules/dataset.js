// ============================================================
// 数据集状态模块 - 管理 Episode 列表、帧数据、关节数据
// ============================================================
import { JOINT_NAMES } from '@/constants'
import { generateMockEpisode, generateFrameData, generateJointData } from '@/mock'

const state = {
  /** 全部 episode 列表 */
  episodes: [],
  /** 当前选中的 episode ID */
  currentEpisodeId: null,
  /** 当前 episode 的详情 */
  currentEpisode: null,
  /** 帧数据列表 [{ frameIndex, timestamp, action, observation, ... }] */
  frames: [],
  /** 关节时序数据 { shoulder_pan_pos: [...], ... } */
  jointData: {},
  /** 参考轨迹数据 */
  refData: {},
  /** 时间轴（秒） */
  timeAxis: [],
  /** 搜索关键词 */
  searchQuery: '',
  /** 加载状态 */
  loading: false
}

const getters = {
  /** 当前帧的观测数据 */
  currentFrameData: (state) => {
    if (!state.frames.length || state.frames.length <= 0) return null
    return state.frames[state.currentFrameIndex] || null
  },
  /** 筛选后的 episode 列表 */
  filteredEpisodes: (state) => {
    if (!state.searchQuery) return state.episodes
    const q = state.searchQuery.toLowerCase()
    return state.episodes.filter((ep) => ep.task.toLowerCase().includes(q))
  },
  /** 关节数据数组（用于图表） */
  jointDataArray: (state) => {
    return JOINT_NAMES.map((name) => ({
      name,
      data: state.jointData[name] || [],
      ref: state.refData[name] || []
    }))
  }
}

const mutations = {
  SET_EPISODES(state, episodes) {
    state.episodes = episodes
  },
  SET_CURRENT_EPISODE_ID(state, id) {
    state.currentEpisodeId = id
  },
  SET_CURRENT_EPISODE(state, episode) {
    state.currentEpisode = episode
  },
  SET_FRAMES(state, frames) {
    state.frames = frames
  },
  SET_JOINT_DATA(state, { jointData, refData, timeAxis }) {
    state.jointData = jointData
    state.refData = refData
    state.timeAxis = timeAxis
  },
  SET_SEARCH_QUERY(state, query) {
    state.searchQuery = query
  },
  SET_LOADING(state, loading) {
    state.loading = loading
  },
  CLEAR_EPISODE_DATA(state) {
    state.currentEpisode = null
    state.frames = []
    state.jointData = {}
    state.refData = {}
    state.timeAxis = []
  }
}

const actions = {
  /**
   * 加载 episode 列表
   */
  loadEpisodes({ commit }) {
    commit('SET_LOADING', true)
    // 使用 Mock 数据 - 实际项目改为 API 调用
    const mockEpisodes = Array.from({ length: 20 }, (_, i) => generateMockEpisode(i))
    commit('SET_EPISODES', mockEpisodes)
    commit('SET_LOADING', false)
  },

  /**
   * 加载指定 episode 的完整数据
   * 触发后自动重置播放状态
   */
  loadEpisodeData({ commit, dispatch }, episodeId) {
    commit('SET_CURRENT_EPISODE_ID', episodeId)
    commit('CLEAR_EPISODE_DATA')

    // 从 mock 生成 episode 详情
    const episode = generateMockEpisode(parseInt(episodeId.replace('episode_', '')) || 0)
    commit('SET_CURRENT_EPISODE', episode)

    // 生成帧数据
    const totalFrames = episode.total_frames || 383
    const frames = Array.from({ length: totalFrames }, (_, i) =>
      generateFrameData(episodeId, i)
    )
    commit('SET_FRAMES', frames)

    // 生成关节时序数据
    const { jointData, refData, timeAxis } = generateJointData(totalFrames)
    commit('SET_JOINT_DATA', { jointData, refData, timeAxis })

    // 同步更新 player 模块的总帧数
    commit('player/SET_TOTAL_FRAMES', totalFrames, { root: true })
    commit('player/SET_CURRENT_FRAME', 0, { root: true })
    commit('player/CLEAR_CACHE', null, { root: true })
  },

  /**
   * 设置搜索关键词
   */
  setSearchQuery({ commit }, query) {
    commit('SET_SEARCH_QUERY', query)
  }
}

export default {
  namespaced: true,
  state,
  getters,
  mutations,
  actions
}
