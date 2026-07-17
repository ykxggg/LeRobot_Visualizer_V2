// ============================================================
// 帧数据 & 图片 API 接口
// ============================================================
import request from './request'

/**
 * 获取单帧图片（base64）
 * @param {string} episodeId
 * @param {number} frameIndex
 * @param {string} camera - 'up' | 'side'
 * @returns {Promise}
 */
export function fetchFrameImage(episodeId, frameIndex, camera) {
  return request.get(`/frames/${episodeId}/${frameIndex}/image`, {
    params: { camera }
  })
}

/**
 * 获取单帧观测 JSON 数据
 * @param {string} episodeId
 * @param {number} frameIndex
 * @returns {Promise}
 */
export function fetchFrameData(episodeId, frameIndex) {
  return request.get(`/frames/${episodeId}/${frameIndex}/data`)
}

/**
 * 获取批量帧数据
 * @param {string} episodeId
 * @param {Array<number>} frameIndices
 * @returns {Promise}
 */
export function fetchBatchFrames(episodeId, frameIndices) {
  return request.post(`/frames/${episodeId}/batch`, { frame_indices: frameIndices })
}
