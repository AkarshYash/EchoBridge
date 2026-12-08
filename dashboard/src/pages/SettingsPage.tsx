import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { adminApi, authApi } from '../services/api'
import { useAuth } from '../hooks/useAuth'
import toast from 'react-hot-toast'
import Spinner from '../components/common/Spinner'

export default function SettingsPage() {
  const { user } = useAuth()
  const qc = useQueryClient()

  // Retention policy
  const { data: policy, isLoading: policyLoading } = useQuery({
    queryKey: ['retention-policy'],
    queryFn: adminApi.retentionPolicy,
  })

  const [retentionDays, setRetentionDays] = useState<number>(90)
  const [autoDelete, setAutoDelete] = useState<boolean>(true)
  const [grace, setGrace] = useState<number>(7)

  // Sync state from query
  if (policy && retentionDays === 90 && policy.retention_days) {
    setRetentionDays(policy.retention_days)
    setAutoDelete(policy.auto_delete_enabled)
    setGrace(policy.grace_period_days)
  }

  const retentionMutation = useMutation({
    mutationFn: () => adminApi.updateRetentionPolicy(retentionDays, autoDelete, grace),
    onSuccess: () => { toast.success('Retention policy saved'); qc.invalidateQueries({ queryKey: ['retention-policy'] }) },
    onError: () => toast.error('Failed to save policy'),
  })

  // Change password
  const [currentPw, setCurrentPw] = useState('')
  const [newPw, setNewPw] = useState('')
  const pwMutation = useMutation({
    mutationFn: () => authApi.changePassword(currentPw, newPw),
    onSuccess: () => { toast.success('Password changed'); setCurrentPw(''); setNewPw('') },
    onError: () => toast.error('Password change failed'),
  })

  return (
    <div className="p-6 max-w-2xl mx-auto space-y-6">
      <h1 className="text-2xl font-bold text-gray-900">Settings</h1>

      {/* Profile */}
      <section className="bg-white border border-gray-200 rounded-xl p-5">
        <h2 className="font-semibold text-gray-800 mb-3">Profile</h2>
        <p className="text-sm text-gray-600"><span className="font-medium">Name:</span> {user?.full_name}</p>
        <p className="text-sm text-gray-600 mt-1"><span className="font-medium">Email:</span> {user?.email}</p>
        <p className="text-sm text-gray-600 mt-1"><span className="font-medium">Role:</span> {user?.role}</p>
      </section>

      {/* Change Password */}
      <section className="bg-white border border-gray-200 rounded-xl p-5">
        <h2 className="font-semibold text-gray-800 mb-3">Change Password</h2>
        <div className="space-y-3">
          <input
            type="password"
            placeholder="Current password"
            value={currentPw}
            onChange={e => setCurrentPw(e.target.value)}
            className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-brand-500"
          />
          <input
            type="password"
            placeholder="New password (min 8 chars, 1 uppercase, 1 digit)"
            value={newPw}
            onChange={e => setNewPw(e.target.value)}
            className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-brand-500"
          />
          <button
            onClick={() => pwMutation.mutate()}
            disabled={!currentPw || !newPw || pwMutation.isPending}
            className="bg-brand-500 hover:bg-brand-600 disabled:opacity-50 text-white text-sm px-4 py-2 rounded-lg"
          >
            Update Password
          </button>
        </div>
      </section>

      {/* Retention Policy */}
      <section className="bg-white border border-gray-200 rounded-xl p-5">
        <h2 className="font-semibold text-gray-800 mb-3">Recording Retention</h2>
        {policyLoading ? (
          <Spinner />
        ) : (
          <div className="space-y-4">
            <label className="flex items-center gap-3">
              <input
                type="checkbox"
                checked={autoDelete}
                onChange={e => setAutoDelete(e.target.checked)}
                className="accent-brand-500 w-4 h-4"
              />
              <span className="text-sm text-gray-700">Auto-delete recordings after retention period</span>
            </label>
            <div className="flex items-center gap-3">
              <label className="text-sm text-gray-700 w-36">Retain for (days)</label>
              <input
                type="number"
                min={1}
                max={3650}
                value={retentionDays}
                onChange={e => setRetentionDays(Number(e.target.value))}
                className="w-24 border border-gray-300 rounded-lg px-3 py-1.5 text-sm focus:outline-none focus:ring-2 focus:ring-brand-500"
              />
            </div>
            <div className="flex items-center gap-3">
              <label className="text-sm text-gray-700 w-36">Grace period (days)</label>
              <input
                type="number"
                min={0}
                max={90}
                value={grace}
                onChange={e => setGrace(Number(e.target.value))}
                className="w-24 border border-gray-300 rounded-lg px-3 py-1.5 text-sm focus:outline-none focus:ring-2 focus:ring-brand-500"
              />
            </div>
            <button
              onClick={() => retentionMutation.mutate()}
              disabled={retentionMutation.isPending}
              className="bg-brand-500 hover:bg-brand-600 disabled:opacity-50 text-white text-sm px-4 py-2 rounded-lg"
            >
              Save Policy
            </button>
          </div>
        )}
      </section>
    </div>
  )
}
