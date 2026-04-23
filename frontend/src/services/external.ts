import axios from 'axios'

export async function getExternalEmployeeInfo(): Promise<any> {
  const base = String(import.meta.env.VITE_EXTERNAL_API_BASE || '').replace(/\/$/, '')
  const endpoint = String(import.meta.env.VITE_EXTERNAL_EMPLOYEE_INFO_ENDPOINT || '/api/user/employee-info')
  const isInternalApi = endpoint.startsWith('/api/')
  const url = endpoint.startsWith('http') ? endpoint : (isInternalApi ? endpoint : `${base}${endpoint.startsWith('/') ? '' : '/'}${endpoint}`)

  // 使用登錄階段落到 localStorage 的 external_token 作為員工信息接口的 Bearer Token
  const token = localStorage.getItem('external_token') || ''
  if (!url || !token) {
    throw new Error('外部接口未配置或缺少 external_token')
  }

  const headers: Record<string, string> = { Accept: 'application/json' }
  const lang = String(localStorage.getItem('VITE_APP_LANGUAGE') || import.meta.env.VITE_APP_LANGUAGE || '')
  const tenantId = String(localStorage.getItem('VITE_APP_TENANT_ID') || import.meta.env.VITE_APP_TENANT_ID || '')
  const platform = String(localStorage.getItem('VITE_APP_PLATFORM') || import.meta.env.VITE_APP_PLATFORM || '')

  if (lang) {
    headers['language'] = lang
    headers['Accept-Language'] = lang
  }
  if (tenantId) headers['tenant-id'] = tenantId
  if (platform) headers['platform'] = platform
  headers['Authorization'] = `Bearer ${token}`

  const resp = await axios.get(url, { headers })
  return resp.data
}
