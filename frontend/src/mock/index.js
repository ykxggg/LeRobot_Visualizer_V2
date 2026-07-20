// ============================================================
// Mock 数据生成器 - 模拟 LeRobot V3 后端数据
// 用于开发调试，实际使用时替换为真实 API 调用
// ============================================================
import { JOINT_NAMES } from '@/constants'

let cachedParseResult = null

async function loadParseResult() {
  if (cachedParseResult) return cachedParseResult
  const url = new URL('./parse_result.json', import.meta.url)
  const res = await fetch(url)
  cachedParseResult = await res.json()
  return cachedParseResult
}

const FALLBACK_TASKS = [
  'pink lego brick into the transparent box',
  'blue screwdriver onto the charging dock',
]

export async function loadMockEpisodes() {
  return await loadParseResult()
}

/**
 * 从本地 parse_result.json 读取 Episode 条目（异步）
 * 若 index 超出范围则 fallback 到动态生成
 * @param {number} index
 * @returns {Promise<Object>}
 */
export async function generateMockEpisode(index) {
  try {
    const data = await loadParseResult()
    const meta = data.episodes_meta[index]
    if (meta) {
      const task = Array.isArray(meta.tasks) ? meta.tasks[0] : meta.tasks
      const fps = data.info.fps
      const totalFrames = meta.length
      const duration = totalFrames / fps
      return {
        episode_id: `episode_${meta.episode_index}`,
        task: task || 'unknown task',
        total_frames: totalFrames,
        fps,
        duration: parseFloat(duration.toFixed(2)),
        timestamp: `00:${String(Math.floor(duration)).padStart(2, '0')}`
      }
    }
  } catch (e) {
    console.warn('[mock] 读取 parse_result.json 失败，使用 fallback 数据', e)
  }

  const id = `episode_${index}`
  const totalFrames = 3029
  const fps = 29.97
  const duration = totalFrames / fps
  const taskIndex = index % FALLBACK_TASKS.length

  return {
    episode_id: id,
    task: FALLBACK_TASKS[taskIndex],
    total_frames: totalFrames,
    fps,
    duration: parseFloat(duration.toFixed(2)),
    timestamp: `00:${String(Math.floor(duration)).padStart(2, '0')}`
  }
}

/**
 * 生成单帧观测数据
 * @param {string} episodeId
 * @param {number} frameIndex
 * @returns {Object}
 */
export function generateFrameData(episodeId, frameIndex) {
  const t = frameIndex / 30 // 时间（秒）

  // 模拟 6 维关节位姿，随时间变化的正弦曲线
  const jointPositions = JOINT_NAMES.map((_, i) => {
    const baseAngle = [0, -30, 20, -10, 15, 0][i] || 0
    const amplitude = [40, 50, 60, 30, 45, 25][i] || 30
    const phase = [0, 0.5, 1.0, 1.5, 2.0, 2.5][i] || 0
    return baseAngle + amplitude * Math.sin(t * 0.5 + phase)
  })

  // 模拟 7 维 action 数据
  const actions = jointPositions.map((v) => v + (Math.random() - 0.5) * 5)

  return {
    frame_index: frameIndex,
    episode_index: episodeId,
    timestamp: parseFloat(t.toFixed(3)),
    action: actions,
    observation: {
      state: jointPositions.map((v) => parseFloat(v.toFixed(4)))
    },
    index: frameIndex
  }
}

/**
 * 生成关节时序数据（用于 ECharts 折线图）
 * @param {number} totalFrames
 * @param {number} fps
 * @returns {Object} { jointData, refData, timeAxis }
 */
export function generateJointData(totalFrames = 383, fps = 30) {
  const timeAxis = []
  const jointData = {}
  const refData = {}

  // 初始化关节数据数组
  JOINT_NAMES.forEach((name) => {
    jointData[name] = []
    refData[name] = []
  })

  // 正弦波参数：每个关节不同
  const params = [
    { amp: 40, phase: 0, offset: 0, freq: 0.5 }, // shoulder_pan
    { amp: 50, phase: 0.5, offset: -30, freq: 0.45 }, // shoulder_lift
    { amp: 60, phase: 1.0, offset: 20, freq: 0.55 }, // elbow_flex
    { amp: 30, phase: 1.5, offset: -10, freq: 0.6 }, // wrist_flex
    { amp: 45, phase: 2.0, offset: 15, freq: 0.4 }, // wrist_roll
    { amp: 25, phase: 2.5, offset: 0, freq: 0.35 } // gripper
  ]

  for (let i = 0; i < totalFrames; i++) {
    const t = i / fps
    timeAxis.push(parseFloat(t.toFixed(3)))

    JOINT_NAMES.forEach((name, idx) => {
      const p = params[idx]
      // 实际值（带噪声）
      const actual = p.offset + p.amp * Math.sin(t * p.freq + p.phase)
      const noise = (Math.random() - 0.5) * 3
      jointData[name].push(parseFloat((actual + noise).toFixed(2)))

      // 参考值（无噪声）
      const ref = p.offset + p.amp * Math.sin(t * p.freq + p.phase)
      refData[name].push(parseFloat(ref.toFixed(2)))
    })
  }

  return { jointData, refData, timeAxis }
}

/**
 * 获取 mock 帧图片（base64）
 * 委托给 utils 中的 generateMockFrame
 */
export { generateMockFrame } from '@/utils'


export const IS_TEST_ENV = import.meta.env.VITE_TEST_ENV === 'true'
/** 测试视频 URL */
export const TEST_VIDEO_URL = 'media/episode_000000_fix.mp4'
