// ============================================================
// Doctor 诊断 API 接口
// 调用后端进行数据集健康检查
// ============================================================
import request from './request'

/**
 * 运行诊断检查
 * @param {Object} options
 * @param {string} [options.localPath] - 本地数据集路径
 * @param {string} [options.repoId] - HuggingFace 仓库 ID
 * @param {number} [options.maxEpisodes] - 最大检查 episode 数
 * @param {string} [options.checks] - 逗号分隔的检查项名称
 * @returns {Promise<Object>} DoctorReport
 */
export async function runDoctorDiagnostics({ local_path}) {
  const response = await request.post('/doctor', {
    local_path: local_path || null
  })
  return response
}
