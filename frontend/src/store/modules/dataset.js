// ============================================================
// 数据集状态模块 - 管理 Episode 列表、帧数据、关节数据
// ============================================================
import { loadMockEpisodes } from '@/mock'
import { parseDataset } from '@/api/dataset'
import { setDataset, getEpisodeFrames, getEpisodeMeta, getDatasetInfo } from '@/store/cache/datasetCache'

const state = {
  /** 全部 episode 列表 */
  episodes: [],
  /** 当前选中的 episode ID */
  currentEpisodeId: null,
  /** 当前 episode 的详情 */
  currentEpisode: null,
  /** 帧数据列表 [{ frameIndex, timestamp, action, observation, ... }] */
  frames: [],
  /** 参考轨迹数据 */
  refData: {},
  /** 时间轴（秒） */
  timeAxis: [],
  /** 搜索关键词 */
  searchQuery: '',
  /** 加载状态 */
  loading: false,
  /** 当前数据集文件夹路径 */
  datasetPath: '',
  /** 当前数据集信息 */
  datasetInfo: null,
  /** 导航栏标题 */
  navTitle: '',
  /** 原始数据集（已移至外部缓存 datasetCache） */
  currentVideos: [],
  currentVideoNames: [],
  cameraViews: [],
  showLables: ['left_hand/tracks', 'right_hand/tracks']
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
  SET_REF_DATA(state, { refData, timeAxis }) {
    state.refData = refData
    state.timeAxis = timeAxis
  },
  SET_SEARCH_QUERY(state, query) {
    state.searchQuery = query
  },
  SET_LOADING(state, loading) {
    state.loading = loading
  },
  SET_DATASET_PATH(state, path) {
    state.datasetPath = path
  },
  SET_DATASET_INFO(state, info) {
    state.datasetInfo = info
  },
  SET_NAV_TITLE(state, title) {
    state.navTitle = title
  },
  SET_DATASET(state, dataset) {
    setDataset(dataset)
  },
  CLEAR_EPISODE_DATA(state) {
    state.currentEpisode = null
    state.frames = []
    state.refData = {}
    state.timeAxis = []
    state.cameraViews = []
    state.currentVideos = []
    state.currentVideoNames = []
  },
  SET_CURRENT_VIDEOS(state, videos) {
    state.currentVideos = videos
  },
  SET_CURRENT_VIDEO_NAMES(state, names) {
    state.currentVideoNames = names
  },
  SET_CAMERA_VIEWS(state, views) {
    state.cameraViews = views
  },
  SET_SHOW_LABLE(state, lables) {
    state.showLables = lables
  },
}

const actions = {
  async loadDataset({ commit }) {
    commit('SET_LOADING', true)
    commit('SET_NAV_TITLE', 's3_data')
    const dataset = await loadMockEpisodes()
    commit('SET_DATASET', dataset)
    const episodes = dataset.episodes_meta.map((meta, i) => ({
      episode_id: i,
      task: meta.tasks[0],
      timestamp: Object.values(meta['video'])[0].to_timestamp || ''
    }))
    commit('SET_EPISODES', episodes)
    commit('SET_LOADING', false)
  },

  async loadEpisodeData({ commit, state }, episodeId) {
    commit('SET_CURRENT_EPISODE_ID', episodeId)
    commit('CLEAR_EPISODE_DATA')

    const episodeMeta = getEpisodeMeta(episodeId)
    const episode = state.episodes?.[episodeId] || null
    commit('SET_CURRENT_EPISODE', episode)

    if (!episode) return

    commit('SET_CURRENT_VIDEOS', episodeMeta?.video || [])
    commit('SET_CURRENT_VIDEO_NAMES', Object.keys(episodeMeta?.video || {}))

    const frames = getEpisodeFrames(episodeId)
    const showFrames = frames.map(f => Object.fromEntries(state.showLables.map(k => [k, f[k]])))
    commit('SET_FRAMES', Object.freeze(showFrames))

    const cameraView = Object.entries(episodeMeta?.video || {}).map(([key, val]) => ({
      key,
      label: key,
      path: val.path
    }))
    commit('SET_CAMERA_VIEWS', cameraView)

    const totalFrames = episodeMeta?.length || 1
    commit('player/SET_TOTAL_FRAMES', totalFrames, { root: true })
    commit('player/SET_CURRENT_FRAME', 0, { root: true })
    commit('player/SET_FPS', getDatasetInfo()?.fps || 30, { root: true })
  },

  /**
   * 设置搜索关键词
   */
  setSearchQuery({ commit }, query) {
    commit('SET_SEARCH_QUERY', query)
  },

  /**
   * 从本地文件夹路径加载数据集（请求后端 /api/parse）
   */
  async loadFromDirectory({ commit }, path) {
    commit('SET_LOADING', true)
    commit('SET_DATASET_PATH', path)
    commit('SET_NAV_TITLE', path)
    try {
      const data = await parseDataset(path)
      commit('SET_DATASET', data)
      commit('SET_DATASET_INFO', data.info)
      if (data.episodes_meta && data.episodes_meta.length > 0) {
        const episodes = data.episodes_meta.map((meta, i) => ({
          episode_id: i,
          task: meta.tasks[0],
          timestamp: Object.values(meta['video'])[0].to_timestamp || ''
        }))
        commit('SET_EPISODES', episodes)
      }
    } catch (e) {
      console.error('[loadFromDirectory]', e)
      if (e && e.msg) {
        this.$message && this.$message.error(e.msg)
      }
    } finally {
      commit('SET_LOADING', false)
    }
  },

  async loadFromDirectory({ commit }, path) {
    commit('SET_LOADING', true)
    commit('SET_DATASET_PATH', path)
    commit('SET_NAV_TITLE', path)
    try {
      const data = await parseDataset(path)
      commit('SET_DATASET_INFO', data)
      if (data.episodes_meta && data.episodes_meta.length > 0) {
        const episodes = data.episodes_meta.map((meta, i) => ({
          id: `episode_${i}`,
          task: (data.tasks && data.tasks[i]) || `episode_${i}`,
          total_frames: meta.total_frames || 0,
          fps: (data.info && data.info.fps) || 30,
          data: data.episodes_data ? data.episodes_data[i] : null
        }))
        commit('SET_EPISODES', episodes)
      }
    } catch (e) {
      console.error('[loadFromDirectory]', e)
      if (e && e.msg) {
        this.$message && this.$message.error(e.msg)
      }
    } finally {
      commit('SET_LOADING', false)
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
