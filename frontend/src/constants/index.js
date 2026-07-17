// ============================================================
// 全局常量配置
// ============================================================

/** API 基础路径 */
export const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || '/api'

/** 关节名称列表（6 个自由度） */
export const JOINT_NAMES = [
  'shoulder_pan_pos',
  'shoulder_lift_pos',
  'elbow_flex_pos',
  'wrist_flex_pos',
  'wrist_roll_pos',
  'gripper_pos'
]

/** 关节曲线配色方案 */
export const JOINT_COLORS = [
  '#409EFF', // 蓝 - shoulder_pan
  '#67C23A', // 绿 - shoulder_lift
  '#A0CFFF', // 浅蓝 - elbow_flex
  '#E6A23C', // 橙 - wrist_flex
  '#9B59B6', // 紫 - wrist_roll
  '#00BCD4' // 青 - gripper
]

/** 参考轨迹虚线样式 */
export const REFERENCE_LINE_STYLE = {
  type: 'dashed',
  width: 1,
  opacity: 0.5
}

/** 默认播放帧率 (FPS) */
export const DEFAULT_FPS = 30

/** 播放倍速选项 */
export const SPEED_OPTIONS = [0.5, 1, 1.5, 2]

/** 默认倍速 */
export const DEFAULT_SPEED = 1

/** 相机视角列表 */
export const CAMERA_VIEWS = [
  { key: 'up', label: 'up' },
  { key: 'side', label: 'side' }
]

/** 布局尺寸 localStorage Key */
export const LAYOUT_STORAGE_KEY = 'lerobot_layout_sizes'

/** 播放进度 localStorage Key */
export const PLAYBACK_STORAGE_KEY = 'lerobot_playback_state'

/** 视频帧模拟 base64 图片缓存数量 */
export const FRAME_CACHE_SIZE = 200
