// ============================================================
// Doctor 诊断 API 接口
// 调用 lerobot-doctor 后端进行数据集健康检查
// ============================================================
import request from './request'

/**
 * Doctor 后端 URL（可通过环境变量配置）
 * 若未配置，则回退使用 API_BASE_URL（/api/doctor）
 */
const DOCTOR_BACKEND_URL = import.meta.env.VITE_DOCTOR_BACKEND_URL || ''

/**
 * 判断 Doctor 后端是否已配置
 * @returns {boolean}
 */
export function isDoctorBackendEnabled() {
  return !!DOCTOR_BACKEND_URL
}

/**
 * 获取完整的 Doctor API 地址
 * @returns {string}
 */
export function getDoctorUrl() {
  const base = DOCTOR_BACKEND_URL || ''
  return base ? `${base}/api/doctor` : '/api/doctor'
}

/**
 * 运行诊断检查
 * @param {Object} options
 * @param {string} [options.localPath] - 本地数据集路径
 * @param {string} [options.repoId] - HuggingFace 仓库 ID
 * @param {number} [options.maxEpisodes] - 最大检查 episode 数
 * @param {string} [options.checks] - 逗号分隔的检查项名称
 * @returns {Promise<Object>} DoctorReport
 */
export async function runDoctorDiagnostics({ localPath, repoId, maxEpisodes, checks } = {}) {
  const url = getDoctorUrl()
  const response = await request.post(url, {
    local_path: localPath || null,
    repo_id: repoId || null,
    max_episodes: maxEpisodes ?? null,
    checks: checks || null
  })
  return response
}
