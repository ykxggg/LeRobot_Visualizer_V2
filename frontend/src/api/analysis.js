// ============================================================
// 数据分析 API 接口
// ============================================================
import request from './request'

/**
 * 获取关节时序数据
 * @param {string} episodeId
 * @returns {Promise}
 */
export function fetchJointTimeseries(episodeId) {
  return request.get(`/analysis/${episodeId}/joints`)
}

/**
 * 获取统计数据
 * @param {string} episodeId
 * @returns {Promise}
 */
export function fetchStatistics(episodeId) {
  return request.get(`/analysis/${episodeId}/statistics`)
}
