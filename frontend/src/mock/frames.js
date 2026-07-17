// ============================================================
// Mock 帧数据（分离模块，便于扩展）
// ============================================================
import { generateFrameData, generateJointData } from './index'

/**
 * 批量生成帧数据列表
 * @param {string} episodeId
 * @param {number} totalFrames
 * @param {number} startIndex
 * @returns {Array}
 */
export function generateFramesBatch(episodeId, totalFrames, startIndex = 0) {
  const frames = []
  const end = Math.min(startIndex + 50, totalFrames)
  for (let i = startIndex; i < end; i++) {
    frames.push(generateFrameData(episodeId, i))
  }
  return frames
}

export { generateJointData }
