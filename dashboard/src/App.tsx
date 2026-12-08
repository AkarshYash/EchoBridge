import { useEffect } from 'react'
import { Routes, Route, Navigate } from 'react-router-dom'
import { useAuth } from './hooks/useAuth'
import { tokens } from './services/api'
import LoginPage from './pages/LoginPage'
import DashboardPage from './pages/DashboardPage'
import RecordingsPage from './pages/RecordingsPage'
import EmployeesPage from './pages/EmployeesPage'
import DevicesPage from './pages/DevicesPage'
import AuditLogsPage from './pages/AuditLogsPage'
import SettingsPage from './pages/SettingsPage'
import Layout from './components/common/Layout'
import RequireAuth from './components/auth/RequireAuth'

export default function App() {
  const { loadUser } = useAuth()

  useEffect(() => {
    if (tokens.getAccess()) loadUser()
  }, [loadUser])

  return (
    <Routes>
      <Route path="/login" element={<LoginPage />} />

      <Route element={<RequireAuth><Layout /></RequireAuth>}>
        <Route index element={<Navigate to="/dashboard" replace />} />
        <Route path="/dashboard" element={<DashboardPage />} />
        <Route path="/recordings" element={<RecordingsPage />} />
        <Route path="/employees" element={<EmployeesPage />} />
        <Route path="/devices" element={<DevicesPage />} />
        <Route path="/audit-logs" element={<AuditLogsPage />} />
        <Route path="/settings" element={<SettingsPage />} />
      </Route>

      <Route path="*" element={<Navigate to="/dashboard" replace />} />
    </Routes>
  )
}
