import { useQuery } from '@tanstack/react-query'
import { useAuth } from '../hooks/useAuth'
import { adminApi, orgApi } from '../services/api'
import Spinner from '../components/common/Spinner'
import { Users, Smartphone, Mic2, Upload, AlertTriangle } from 'lucide-react'

function StatCard({
  icon: Icon,
  label,
  value,
  color,
}: {
  icon: React.ElementType
  label: string
  value: number | string
  color: string
}) {
  return (
    <div className="bg-white rounded-xl border border-gray-200 p-5 flex items-center gap-4">
      <div className={`p-3 rounded-lg ${color}`}>
        <Icon className="h-5 w-5" />
      </div>
      <div>
        <p className="text-xs text-gray-500 font-medium uppercase tracking-wide">{label}</p>
        <p className="text-2xl font-bold text-gray-900 mt-0.5">{value}</p>
      </div>
    </div>
  )
}

export default function DashboardPage() {
  const { user } = useAuth()
  const orgId = user?.org_id ?? ''

  const { data: stats, isLoading: statsLoading } = useQuery({
    queryKey: ['admin-stats'],
    queryFn: adminApi.stats,
    enabled: !!orgId,
  })

  const { data: orgStats, isLoading: orgLoading } = useQuery({
    queryKey: ['org-stats', orgId],
    queryFn: () => orgApi.stats(orgId),
    enabled: !!orgId,
  })

  const isLoading = statsLoading || orgLoading

  return (
    <div className="p-6 max-w-6xl mx-auto">
      <h1 className="text-2xl font-bold text-gray-900 mb-1">Dashboard</h1>
      <p className="text-gray-500 text-sm mb-6">Organisation overview</p>

      {isLoading ? (
        <div className="flex items-center justify-center h-40">
          <Spinner />
        </div>
      ) : (
        <>
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-8">
            <StatCard icon={Users} label="Employees" value={stats?.total_employees ?? 0} color="bg-blue-50 text-blue-600" />
            <StatCard icon={Smartphone} label="Active Devices" value={stats?.active_devices ?? 0} color="bg-green-50 text-green-600" />
            <StatCard icon={Mic2} label="Recordings" value={stats?.total_recordings ?? 0} color="bg-brand-50 text-brand-600" />
            <StatCard icon={Upload} label="Pending Uploads" value={stats?.pending_uploads ?? 0} color="bg-yellow-50 text-yellow-600" />
          </div>

          {orgStats && (
            <div className="grid md:grid-cols-2 gap-4">
              {/* Storage */}
              <div className="bg-white rounded-xl border border-gray-200 p-5">
                <h3 className="text-sm font-semibold text-gray-700 mb-3">Storage Usage</h3>
                <div className="flex justify-between text-xs text-gray-500 mb-1">
                  <span>{orgStats.total_recordings_size_gb.toFixed(2)} GB used</span>
                  <span>{orgStats.storage_used_percent}%</span>
                </div>
                <div className="w-full bg-gray-100 rounded-full h-2">
                  <div
                    className="bg-brand-500 h-2 rounded-full"
                    style={{ width: `${Math.min(orgStats.storage_used_percent, 100)}%` }}
                  />
                </div>
              </div>

              {/* Upload status */}
              <div className="bg-white rounded-xl border border-gray-200 p-5">
                <h3 className="text-sm font-semibold text-gray-700 mb-3">Upload Status</h3>
                <div className="space-y-2 text-sm">
                  {orgStats.failed_uploads > 0 && (
                    <div className="flex items-center gap-2 text-red-600">
                      <AlertTriangle size={14} />
                      <span>{orgStats.failed_uploads} upload(s) failed</span>
                    </div>
                  )}
                  {orgStats.pending_uploads > 0 && (
                    <div className="text-yellow-700">
                      {orgStats.pending_uploads} pending upload(s)
                    </div>
                  )}
                  {orgStats.failed_uploads === 0 && orgStats.pending_uploads === 0 && (
                    <span className="text-green-600">All recordings uploaded ✓</span>
                  )}
                </div>
              </div>
            </div>
          )}
        </>
      )}
    </div>
  )
}
