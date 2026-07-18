// ============================================================
// 通用工具函数
// ============================================================

/**
 * 将帧索引格式化为时间字符串 mm:ss.xx
 * @param {number} frameIndex - 当前帧索引
 * @param {number} fps - 帧率
 * @returns {string} 格式化时间
 */
export function formatTime(frameIndex, fps = 30) {
  if (frameIndex == null || fps <= 0) return '00:00.00'
  const totalSeconds = frameIndex / fps
  const minutes = Math.floor(totalSeconds / 60)
  const seconds = totalSeconds % 60
  return `${String(minutes).padStart(2, '0')}:${seconds.toFixed(2).padStart(5, '0')}`
}

/**
 * 将秒数格式化为 mm:ss.xx
 * @param {number} seconds
 * @returns {string}
 */
export function formatSeconds(seconds) {
  if (seconds == null || isNaN(seconds)) return '00:00.00'
  const m = Math.floor(seconds / 60)
  const s = seconds % 60
  return `${String(m).padStart(2, '0')}:${s.toFixed(2).padStart(5, '0')}`
}

/**
 * 将时间字符串（mm:ss.xx 或 mm:ss 或 ss.xx）解析为秒数
 * @param {string} timeStr
 * @returns {number|null}
 */
export function parseTimeToSeconds(timeStr) {
  if (!timeStr || typeof timeStr !== 'string') return null
  const trimmed = timeStr.trim()
  const mmssMatch = trimmed.match(/^(\d{1,2}):(\d{1,2})(?:\.(\d{1,3}))?$/)
  if (mmssMatch) {
    const m = parseInt(mmssMatch[1], 10)
    const s = parseInt(mmssMatch[2], 10)
    const frac = mmssMatch[3] ? parseFloat(`0.${mmssMatch[3]}`) : 0
    if (s >= 60) return null
    return m * 60 + s + frac
  }
  const ssMatch = trimmed.match(/^(\d{1,5})(?:\.(\d{1,3}))?$/)
  if (ssMatch) {
    const s = parseInt(ssMatch[1], 10)
    const frac = ssMatch[2] ? parseFloat(`0.${ssMatch[2]}`) : 0
    return s + frac
  }
  return null
}

/**
 * 数值截断，保留指定位数小数
 * @param {number} value
 * @param {number} decimals
 * @returns {number}
 */
export function truncate(value, decimals = 2) {
  if (value == null || isNaN(value)) return 0
  return Number(value.toFixed(decimals))
}

/**
 * 从 localStorage 读取 JSON 数据
 * @param {string} key
 * @param {*} defaultValue
 * @returns {*}
 */
export function loadFromStorage(key, defaultValue) {
  try {
    const data = localStorage.getItem(key)
    return data ? JSON.parse(data) : defaultValue
  } catch {
    return defaultValue
  }
}

/**
 * 将数据保存到 localStorage
 * @param {string} key
 * @param {*} value
 */
export function saveToStorage(key, value) {
  try {
    localStorage.setItem(key, JSON.stringify(value))
  } catch {
    // 静默失败
  }
}

/**
 * 节流函数
 * @param {Function} fn
 * @param {number} delay
 * @returns {Function}
 */
export function throttle(fn, delay = 16) {
  let timer = null
  return function (...args) {
    if (timer) return
    timer = setTimeout(() => {
      fn.apply(this, args)
      timer = null
    }, delay)
  }
}

/**
 * 防抖函数
 * @param {Function} fn
 * @param {number} delay
 * @returns {Function}
 */
export function debounce(fn, delay = 100) {
  let timer = null
  return function (...args) {
    clearTimeout(timer)
    timer = setTimeout(() => {
      fn.apply(this, args)
    }, delay)
  }
}

/**
 * 生成一个模拟的 base64 图片（带颜色方块和文字）
 * 用于模拟视频帧
 * @param {number} frameIndex - 帧索引
 * @param {string} cameraView - 相机视角 'up' | 'side'
 * @returns {string} data:image/png;base64,...
 */
export function generateMockFrame(frameIndex, cameraView = 'up') {
  // 创建一个 Canvas 生成模拟帧
  const canvas = document.createElement('canvas')
  canvas.width = 640
  canvas.height = 480
  const ctx = canvas.getContext('2d')

  // 底色 - 根据视角略有不同
  const bgColors = {
    up: '#2c3e50',
    side: '#34495e'
  }
  ctx.fillStyle = bgColors[cameraView] || bgColors.up
  ctx.fillRect(0, 0, 640, 480)

  // 绘制一个模拟的机械臂
  const t = (frameIndex % 300) / 300 // 动画进度

  // 底座
  ctx.fillStyle = '#7f8c8d'
  ctx.fillRect(280, 350, 80, 80)

  // 机械臂关节 - 根据帧索引变化位置
  ctx.strokeStyle = '#3498db'
  ctx.lineWidth = 12
  ctx.beginPath()
  const baseX = 320
  const baseY = 350
  const angle1 = -Math.PI / 3 + Math.sin(t * Math.PI * 2) * 0.5
  const len1 = 100
  const joint1X = baseX + Math.cos(angle1) * len1
  const joint1Y = baseY + Math.sin(angle1) * len1
  ctx.moveTo(baseX, baseY)
  ctx.lineTo(joint1X, joint1Y)
  ctx.stroke()

  const angle2 = angle1 + Math.PI / 6 + Math.sin(t * Math.PI * 2 + 1) * 0.4
  const len2 = 80
  const endX = joint1X + Math.cos(angle2) * len2
  const endY = joint1Y + Math.sin(angle2) * len2

  ctx.strokeStyle = '#e74c3c'
  ctx.lineWidth = 8
  ctx.beginPath()
  ctx.moveTo(joint1X, joint1Y)
  ctx.lineTo(endX, endY)
  ctx.stroke()

  // 夹爪
  ctx.fillStyle = '#f39c12'
  ctx.fillRect(endX - 8, endY - 5, 16, 10)

  // 目标方块（橙色边框）
  const targetX = 200 + Math.sin(t * Math.PI * 2) * 80
  const targetY = 200 + Math.cos(t * Math.PI * 2 + 0.5) * 60
  ctx.strokeStyle = '#e67e22'
  ctx.lineWidth = 3
  ctx.strokeRect(targetX - 15, targetY - 15, 30, 30)
  ctx.fillStyle = 'rgba(230, 126, 34, 0.2)'
  ctx.fillRect(targetX - 15, targetY - 15, 30, 30)

  // 帧信息文本
  ctx.fillStyle = '#ecf0f1'
  ctx.font = '14px monospace'
  ctx.fillText(`Frame: ${frameIndex} | Camera: ${cameraView}`, 10, 30)

  return canvas.toDataURL('image/jpeg', 0.85)
}
