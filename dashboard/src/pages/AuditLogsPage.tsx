import { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { adminApi, type AuditFilters } from '../services/api'
import Spinner from '../components/common/Spinner'
import { format } from 'date-fns'
import { ChevronLeft, ChevronRight } from 'lucide-react'

export default function AuditLogsPage() {
  const [filters, setFilters] = useState<AuditFilters>({ page: 1, page_size: 50 })

  const { data, isLoading } = useQuery({
    queryKey: ['audit-logs', filters],
    queryFn: () => adminApi.auditLogs(filters),
  })

  return (
    <div className="p-6 max-w-6xl mx-auto">
      <h1 className="text-2xl font-bold text-gray-900 mb-6">Audit Logs</h1>

      <div className="flex gap-3 flex-wrap mb-5">
        <input
          type="text"
          placeholder="Filter by action"
          className="border border-gray-300 rounded-lg px-3 py-1.5 text-sm w-48 focus:outline-none focus:ring-2 focus:ring-brand-500"
          onChange={e => setFilters(f => ({ ...f, action: e.target.value || undefined, page: 1 }))}
        />
        <input
          type="date"
          className="border border-gray-300 rounded-lg px-3 py-1.5 text-sm focus:outline-none focus:ring-2 focus:ring-brand-500"
          onChange={e => setFilters(f => ({ ...f, date_from: e.target.value || undefined, page: 1 }))}
        />
        <input
          type="date"
          className="border border-gray-300 rounded-lg px-3 py-1.5 text-sm focus:outline-none focus:ring-2 focus:ring-brand-500"
          onChange={e => setFilters(f => ({ ...f, date_to: e.target.value || undefined, page: 1 }))}
        />
      </div>

      {isLoading ? (
        <div className="flex justify-center py-16"><Spinner /></div>
      ) : (
        <div className="bg-white border border-gray-200 rounded-xl overflow-hidden">
          <table className="w-full text-sm">
            <thead className="bg-gray-50 border-b border-gray-200">
              <tr className="text-left text-xs font-medium text-gray-500 uppercase">
                <th className="px-4 py-3">Timestamp</th>
                <th className="px-4 py-3">Action</th>
                <th className="px-4 py-3">User</th>
                <th className="px-4 py-3">Resource</th>
                <th className="px-4 py-3">IP</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-gray-100">
              {(data?.items ?? []).map(log => (
                <tr key={log.id} className="hover:bg-gray-50">
                  <td className="px-4 py-3 text-gray-500 text-xs font-mono">
                    {format(new Date(log.timestamp), 'dd MMM yyyy HH:mm:ss')}
                  </td>
                  <td className="px-4 py-3 font-mono text-xs text-gray-900">{log.action}</td>
                  <td className="px-4 py-3 text-gray-600">{log.user_email ?? '—'}</td>
                  <td className="px-4 py-3 text-xs text-gray-500">
                    {log.resource_type ?? ''} {log.resource_id ? `· ${log.resource_id.substring(0, 8)}…` : ''}
                  </td>
                  <td className="px-4 py-3 text-xs text-gray-500 font-mono">{log.ip_address ?? '—'}</td>
                </tr>
              ))}
              {!data?.items.length && (
                <tr><td colSpan={5} className="text-center py-12 text-gray-400">No audit log entries</td></tr>
              )}
            </tbody>
          </table>

          {data && data.total > data.page_size && (
            <div className="flex items-center justify-between px-4 py-3 border-t border-gray-200 text-sm text-gray-600">
              <span>{data.total} total</span>
              <div className="flex gap-2">
                <button disabled={!data.has_prev} onClick={() => setFilters(f => ({ ...f, page: (f.page ?? 1) - 1 }))} className="p-1 disabled:opacity-40">
                  <ChevronLeft size={18} />
                </button>
                <span>Page {data.page}</span>
                <button disabled={!data.has_next} onClick={() => setFilters(f => ({ ...f, page: (f.page ?? 1) + 1 }))} className="p-1 disabled:opacity-40">
                  <ChevronRight size={18} />
                </button>
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  )
}
