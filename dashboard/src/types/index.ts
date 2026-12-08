// ─── Auth ─────────────────────────────────────────────────────────────────────

export interface User {
  id: string
  email: string
  full_name: string
  role: 'super_admin' | 'org_admin' | 'org_manager' | 'org_viewer' | 'employee'
  org_id: string | null
  is_active: boolean
  is_verified: boolean
}

export interface TokenResponse {
  access_token: string
  refresh_token: string
  token_type: string
  expires_in: number
}

export interface LoginResponse {
  user: User
  tokens: TokenResponse
}

// ─── Organization ─────────────────────────────────────────────────────────────

export interface Organization {
  id: string
  name: string
  slug: string
  is_active: boolean
  max_devices: number
  max_employees: number
  max_storage_gb: number
  settings: Record<string, unknown> | null
}

export interface OrgStats {
  org_id: string
  total_employees: number
  total_devices: number
  active_devices: number
  total_recordings: number
  total_recordings_size_gb: number
  pending_uploads: number
  failed_uploads: number
  storage_used_percent: number
}

// ─── Employee ─────────────────────────────────────────────────────────────────

export interface Employee {
  id: string
  org_id: string
  user_id: string | null
  employee_number: string | null
  phone_number: string | null
  department: string | null
  position: string | null
  full_name: string | null
  email: string | null
}

// ─── Device ───────────────────────────────────────────────────────────────────

export interface Device {
  id: string
  org_id: string
  employee_id: string
  device_id: string
  device_name: string
  manufacturer: string | null
  model: string | null
  android_version: string | null
  app_version: string | null
  is_active: boolean
  last_seen_at: string | null
  last_sync_at: string | null
  employee_name: string | null
}

export interface DeviceRegistrationCode {
  registration_code: string
  expires_at: string
  employee_id: string
  employee_name: string
}

// ─── Recording ────────────────────────────────────────────────────────────────

export type CallDirection = 'incoming' | 'outgoing' | 'unknown'
export type CallType = 'sim_call' | 'whatsapp' | 'telegram' | 'signal' | 'unknown'
export type UploadStatus = 'pending' | 'in_progress' | 'completed' | 'failed' | 'retrying'

export interface Recording {
  id: string
  org_id: string
  device_id: string
  employee_id: string
  duration_seconds: number
  file_size: number
  phone_number: string
  contact_name: string | null
  direction: CallDirection
  call_type: CallType
  recorded_at: string
  uploaded_at: string | null
  deleted_at: string | null
  upload_status: UploadStatus | null
  employee_name: string | null
  device_name: string | null
}

// ─── Audit Log ────────────────────────────────────────────────────────────────

export interface AuditLog {
  id: string
  org_id: string | null
  user_id: string | null
  action: string
  resource_type: string | null
  resource_id: string | null
  ip_address: string | null
  details: Record<string, unknown> | null
  timestamp: string
  user_email: string | null
}

// ─── Generic ──────────────────────────────────────────────────────────────────

export interface PaginatedResponse<T> {
  items: T[]
  total: number
  page: number
  page_size: number
  has_next: boolean
  has_prev: boolean
}

export interface ApiError {
  detail: string
  code?: string
}
