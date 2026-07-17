// ============================================================
// Axios HTTP 请求实例 - 统一拦截器配置
// ============================================================
import axios from 'axios'
import { API_BASE_URL } from '@/constants'

const request = axios.create({
  baseURL: API_BASE_URL,
  timeout: 30000,
  headers: {
    'Content-Type': 'application/json'
  }
})

// 请求拦截器
request.interceptors.request.use(
  (config) => config,
  (error) => Promise.reject(error)
)

// 响应拦截器
request.interceptors.response.use(
  (response) => response.data,
  (error) => {
    console.error('[API Error]', error)
    return Promise.reject(error)
  }
)

export default request
