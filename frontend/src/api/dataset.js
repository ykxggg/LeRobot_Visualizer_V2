// ============================================================
// 数据集 & Episode API 接口
// ============================================================
import request from './request'

/**
 * 获取全部 episode 列表（含搜索）
 * @param {Object} params - { search, page, page_size }
 * @returns {Promise}
 */
export function fetchEpisodes(params) {
  return request.get('/episodes', { params })
}

/**
 * 获取单个 episode 详情
 * @param {string} episodeId
 * @returns {Promise}
 */
export function fetchEpisodeDetail(episodeId) {
  return request.get(`/episodes/${episodeId}`)
}

/**
 * 获取指定 episode 的帧列表
 * @param {string} episodeId
 * @param {Object} params - { start, end }
 * @returns {Promise}
 */
export function fetchEpisodeFrames(episodeId, params) {
  return request.get(`/episodes/${episodeId}/frames`, { params })
}

/**
 * 解析本地数据集路径，获取数据集信息
 * @param {string} path - 本地数据集绝对路径
 * @returns {Promise}
 */
export function parseDataset(path) {
  return request.post('/parse', { path })
}
