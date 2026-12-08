import { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { format } from 'date-fns'
import { recordingApi, type RecordingFilters } from '../services/api'
import Badge from '../components/common/Badge'
import AudioPlayer from '../components/recordings/AudioPlayer'
import type { Recording, UploadStatus } from '../types'
import Spinner from '../components/common/Spinner'
import { Download, Play, Trash2, ChevronLeft, ChevronRight } from 'lucide-react'
import toast from 'react-hot-toast'
import { useMutation, useQueryClient } from '@tanstack/react-query'

function statusVariant(s: UploadStatus | null): 'green' | 'red' | 'yellow' | 'blue' | 'gray' {
  if (!s) return 'gray'
  if (s === 'completed') return 'green'
  if (s === 'failed') return 'red'
  if (s === 'in_progress') return 'blue'
  if (s === 'retrying') return 'yellow'
  return 'gray'
}

function formatDuration(seconds: number) {
  const m = Math.floor(seconds / 60)
  const s = seconds % 60
  return `${m}:${String(s).padStart(2, '0')}`
}

export default function RecordingsPage() {
  const [filters, setFilters] = useState<RecordingFilters>({ page: 1, page_size: 20 })
  const [playing, setPlaying] = useState<Recording | null>(null)
  const qc = useQueryClient()

  const { data, isLoading } = useQuery({
    queryKey: ['recordings', filters],
    queryFn: () => recordingApi.list(filters),
  })

  const deleteMutation = useMutation({
    mutationFn: recordingApi.delete,
    onSuccess: () => {
      toast.success('Recording deleted')
      qc.invalidateQueries({ queryKey: ['recordings'] })
    },
    onError: () => toast.error('Delete failed'),
  })

  const handleDownload = async (rec: Recording) => {
    try {
      const { download_url, filename } = await recordingApi.downloadUrl(rec.id)
      const a = document.createElement('a')
      a.href = download_url
      a.download = filename
      a.click()
    } catch {
      toast.error('Failed to get download URL')
    }
  }

  return (
    <div className="p-6 max-w-7xl mx-auto">
      <h1 className="text-2xl font-bold text-gray-900 mb-6">Recordings</h1>

      {/* Filters */}
      <div className="bg-white border border-gray-200 rounded-xl p-4 mb-5 flex flex-wrap gap-3">
        <input
          type="text"
          placeholder="Phone number"
          className="border border-gray-300 rounded-lg px-3 py-1.5 text-sm w-40 focus:outline-none focus:ring-2 focus:ring-brand-500"
          onChange={e => setFilters(f => ({ ...f, phone_number: e.target.value || undefined, page: 1 }))}
        />
        <select
          className="border border-gray-300 rounded-lg px-3 py-1.5 text-sm focus:outline-none focus:ring-2 focus:ring-brand-500"
          onChange={e => setFilters(f => ({ ...f, direction: e.target.value || undefined, page: 1 }))}
        >
          <option value="">All directions</option>
          <option value="incoming">Incoming</option>
          <option value="outgoing">Outgoing</option>
        </select>
        <select
          className="border border-gray-300 rounded-lg px-3 py-1.5 text-sm focus:outline-none focus:ring-2 focus:ring-brand-500"
          onChange={e => setFilters(f => ({ ...f, call_type: e.target.value || undefined, page: 1 }))}
        >
          <option value="">All types</option>
          <option value="sim_call">SIM Call</option>
          <option value="whatsapp">WhatsApp</option>
          <option value="telegram">Telegram</option>
          <option value="signal">Signal</option>
        </select>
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
        <select
          className="border border-gray-300 rounded-lg px-3 py-1.5 text-sm focus:outline-none focus:ring-2 focus:ring-brand-500"
          onChange={e => setFilters(f => ({ ...f, upload_status: e.target.value || undefined, page: 1 }))}
        >
          <option value="">All statuses</option>
          <option value="completed">Uploaded</option>
          <option value="pending">Pending</option>
          <option value="failed">Failed</option>
        </select>
      </div>

      {/* Audio Player */}
      {playing && (
        <div className="mb-5">
          <AudioPlayer recording={playing} onClose={() => setPlaying(null)} />
        </div>
      )}

      {/* Table */}
      {isLoading ? (
        <div className="flex justify-center py-16"><Spinner /></div>
      ) : (
        <div className="bg-white border border-gray-200 rounded-xl overflow-hidden">
          <table className="w-full text-sm">
            <thead className="bg-gray-50 border-b border-gray-200">
              <tr className="text-left text-xs font-medium text-gray-500 uppercase tracking-wide">
                <th className="px-4 py-3">Date &amp; Time</th>
                <th className="px-4 py-3">Employee</th>
                <th className="px-4 py-3">Phone</th>
                <th className="px-4 py-3">Direction</th>
                <th className="px-4 py-3">Type</th>
                <th className="px-4 py-3">Duration</th>
                <th className="px-4 py-3">Status</th>
                <th className="px-4 py-3 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-gray-100">
              {(data?.items ?? []).map(rec => (
                <tr key={rec.id} className="hover:bg-gray-50">
                  <td className="px-4 py-3 text-gray-700">
                    {format(new Date(rec.recorded_at), 'dd MMM yyyy HH:mm')}
                  </td>
                  <td className="px-4 py-3 text-gray-700">{rec.employee_name ?? '—'}</td>
                  <td className="px-4 py-3 font-mono text-gray-700">
                    {rec.contact_name ? `${rec.contact_name} (${rec.phone_number})` : rec.phone_number}
                  </td>
                  <td className="px-4 py-3">
                    <Badge
                      label={rec.direction}
                      variant={rec.direction === 'incoming' ? 'blue' : 'green'}
                    />
                  </td>
                  <td className="px-4 py-3 text-gray-500 capitalize">{rec.call_type.replace('_', ' ')}</td>
                  <td className="px-4 py-3 text-gray-700">{formatDuration(rec.duration_seconds)}</td>
                  <td className="px-4 py-3">
                    <Badge label={rec.upload_status ?? 'unknown'} variant={statusVariant(rec.upload_status)} />
                  </td>
                  <td className="px-4 py-3">
                    <div className="flex items-center gap-2 justify-end">
                      {rec.upload_status === 'completed' && (
                        <>
                          <button
                            onClick={() => setPlaying(rec)}
                            className="p-1.5 text-gray-500 hover:text-brand-600 rounded"
                            title="Play"
                          >
                            <Play size={15} />
                          </button>
                          <button
                            onClick={() => handleDownload(rec)}
                            className="p-1.5 text-gray-500 hover:text-brand-600 rounded"
                            title="Download"
                          >
                            <Download size={15} />
                          </button>
                        </>
                      )}
                      <button
                        onClick={() => { if (confirm('Delete this recording?')) deleteMutation.mutate(rec.id) }}
                        className="p-1.5 text-gray-500 hover:text-red-600 rounded"
                        title="Delete"
                      >
                        <Trash2 size={15} />
                      </button>
                    </div>
                  </td>
                </tr>
              ))}
              {!data?.items.length && (
                <tr><td colSpan={8} className="text-center py-12 text-gray-400">No recordings found</td></tr>
              )}
            </tbody>
          </table>

          {/* Pagination */}
          {data && data.total > data.page_size && (
            <div className="flex items-center justify-between px-4 py-3 border-t border-gray-200 text-sm text-gray-600">
              <span>{data.total} total</span>
              <div className="flex gap-2">
                <button
                  disabled={!data.has_prev}
                  onClick={() => setFilters(f => ({ ...f, page: (f.page ?? 1) - 1 }))}
                  className="p-1 disabled:opacity-40"
                >
                  <ChevronLeft size={18} />
                </button>
                <span>Page {data.page}</span>
                <button
                  disabled={!data.has_next}
                  onClick={() => setFilters(f => ({ ...f, page: (f.page ?? 1) + 1 }))}
                  className="p-1 disabled:opacity-40"
                >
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
