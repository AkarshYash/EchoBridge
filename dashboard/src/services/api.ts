import axios, { AxiosError } from 'axios'
import type {
  LoginResponse, TokenResponse, User,
  Organization, OrgStats,
  Employee, Device, DeviceRegistrationCode,
  Recording, AuditLog,
  PaginatedResponse,
} from '../types'

const BASE_URL = import.meta.env.VITE_API_URL || '/api/v1'

export const http = axios.create({ baseURL: BASE_URL })

// ─── Token management ─────────────────────────────────────────────────────────

export const tokens = {
  getAccess: () => localStorage.getItem('access_token'),
  getRefresh: () => localStorage.getItem('refresh_token'),
  set: (t: TokenResponse) => {
    localStorage.setItem('access_token', t.access_token)
    localStorage.setItem('refresh_token', t.refresh_token)
  },
  clear: () => {
    localStorage.removeItem('access_token')
    localStorage.removeItem('refresh_token')
  },
}

// Attach token to every request
http.interceptors.request.use(config => {
  const token = tokens.getAccess()
  if (token) config.headers.Authorization = `Bearer ${token}`
  return config
})

// Auto-refresh on 401
http.interceptors.response.use(
  r => r,
  async (err: AxiosError) => {
    const original = err.config as (typeof err.config & { _retry?: boolean })
    if (err.response?.status === 401 && !original?._retry) {
      original._retry = true
      const refresh = tokens.getRefresh()
      if (refresh) {
        try {
          const { data } = await axios.post<TokenResponse>(`${BASE_URL}/auth/refresh`, { refresh_token: refresh })
          tokens.set(data)
          if (original) {
            original.headers = original.headers ?? {}
            original.headers.Authorization = `Bearer ${data.access_token}`
            return http(original)
          }
        } catch {
          tokens.clear()
          window.location.href = '/login'
        }
      }
    }
    return Promise.reject(err)
  }
)

// ─── Auth ─────────────────────────────────────────────────────────────────────

export const authApi = {
  login: async (email: string, password: string): Promise<LoginResponse> => {
    const { data } = await http.post<LoginResponse>('/auth/login', { email, password })
    tokens.set(data.tokens)
    return data
  },
  logout: async () => {
    await http.post('/auth/logout').catch(() => {})
    tokens.clear()
  },
  me: async (): Promise<User> => {
    const { data } = await http.get<User>('/auth/me')
    return data
  },
  changePassword: async (current_password: string, new_password: string) => {
    await http.post('/auth/change-password', { current_password, new_password })
  },
  register: async (body: {
    organization_name: string
    organization_slug: string
    admin_email: string
    admin_password: string
    admin_full_name: string
  }) => {
    const { data } = await http.post('/auth/register', body)
    tokens.set(data.tokens)
    return data
  },
}

// ─── Organization ─────────────────────────────────────────────────────────────

export const orgApi = {
  get: async (orgId: string): Promise<Organization> => {
    const { data } = await http.get<Organization>(`/organizations/${orgId}`)
    return data
  },
  update: async (orgId: string, body: Partial<Organization>) => {
    const { data } = await http.patch<Organization>(`/organizations/${orgId}`, body)
    return data
  },
  stats: async (orgId: string): Promise<OrgStats> => {
    const { data } = await http.get<OrgStats>(`/organizations/${orgId}/stats`)
    return data
  },
}

// ─── Employees ────────────────────────────────────────────────────────────────

export const employeeApi = {
  list: async (page = 1, pageSize = 20): Promise<PaginatedResponse<Employee>> => {
    const { data } = await http.get<PaginatedResponse<Employee>>('/employees/', { params: { page, page_size: pageSize } })
    return data
  },
  get: async (id: string): Promise<Employee> => {
    const { data } = await http.get<Employee>(`/employees/${id}`)
    return data
  },
  create: async (body: { full_name: string; phone_number?: string; department?: string; position?: string; email?: string; employee_number?: string }) => {
    const { data } = await http.post<Employee>('/employees/', body)
    return data
  },
  update: async (id: string, body: Partial<Employee>) => {
    const { data } = await http.patch<Employee>(`/employees/${id}`, body)
    return data
  },
  delete: async (id: string) => {
    await http.delete(`/employees/${id}`)
  },
}

// ─── Devices ──────────────────────────────────────────────────────────────────

export const deviceApi = {
  list: async (page = 1, pageSize = 20): Promise<PaginatedResponse<Device>> => {
    const { data } = await http.get<PaginatedResponse<Device>>('/devices/', { params: { page, page_size: pageSize } })
    return data
  },
  get: async (id: string): Promise<Device> => {
    const { data } = await http.get<Device>(`/devices/${id}`)
    return data
  },
  generateCode: async (employeeId: string, deviceName: string): Promise<DeviceRegistrationCode> => {
    const { data } = await http.post<DeviceRegistrationCode>('/devices/registration-code', {
      employee_id: employeeId,
      device_name: deviceName,
    })
    return data
  },
  revoke: async (id: string) => {
    await http.delete(`/devices/${id}`)
  },
}

// ─── Recordings ───────────────────────────────────────────────────────────────

export interface RecordingFilters {
  employee_id?: string
  device_id?: string
  phone_number?: string
  direction?: string
  call_type?: string
  date_from?: string
  date_to?: string
  upload_status?: string
  page?: number
  page_size?: number
}

export const recordingApi = {
  list: async (filters: RecordingFilters = {}): Promise<PaginatedResponse<Recording>> => {
    const { data } = await http.get<PaginatedResponse<Recording>>('/recordings/', { params: filters })
    return data
  },
  get: async (id: string): Promise<Recording> => {
    const { data } = await http.get<Recording>(`/recordings/${id}`)
    return data
  },
  downloadUrl: async (id: string): Promise<{ download_url: string; filename: string }> => {
    const { data } = await http.get(`/recordings/${id}/download-url`)
    return data
  },
  streamUrl: async (id: string): Promise<{ stream_url: string; mime_type: string }> => {
    const { data } = await http.get(`/recordings/${id}/stream-url`)
    return data
  },
  delete: async (id: string) => {
    await http.delete(`/recordings/${id}`)
  },
}

// ─── Admin ────────────────────────────────────────────────────────────────────

export interface AuditFilters {
  action?: string
  resource_type?: string
  user_id?: string
  date_from?: string
  date_to?: string
  page?: number
  page_size?: number
}

export const adminApi = {
  stats: async () => {
    const { data } = await http.get('/admin/stats')
    return data
  },
  auditLogs: async (filters: AuditFilters = {}): Promise<PaginatedResponse<AuditLog>> => {
    const { data } = await http.get<PaginatedResponse<AuditLog>>('/admin/audit-logs', { params: filters })
    return data
  },
  retentionPolicy: async () => {
    const { data } = await http.get('/admin/retention-policy')
    return data
  },
  updateRetentionPolicy: async (retention_days: number, auto_delete_enabled: boolean, grace_period_days = 7) => {
    const { data } = await http.put('/admin/retention-policy', null, {
      params: { retention_days, auto_delete_enabled, grace_period_days }
    })
    return data
  },
}
