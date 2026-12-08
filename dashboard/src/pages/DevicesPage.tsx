import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { deviceApi, employeeApi } from '../services/api'
import Spinner from '../components/common/Spinner'
import Badge from '../components/common/Badge'
import toast from 'react-hot-toast'
import { format } from 'date-fns'
import { QrCode, Trash2 } from 'lucide-react'
import type { Device, DeviceRegistrationCode } from '../types'

export default function DevicesPage() {
  const qc = useQueryClient()
  const [page, setPage] = useState(1)
  const [codeModal, setCodeModal] = useState<DeviceRegistrationCode | null>(null)
  const [genEmpId, setGenEmpId] = useState('')
  const [genName, setGenName] = useState('')

  const { data, isLoading } = useQuery({
    queryKey: ['devices', page],
    queryFn: () => deviceApi.list(page, 20),
  })

  const { data: employees } = useQuery({
    queryKey: ['employees-mini'],
    queryFn: () => employeeApi.list(1, 100),
  })

  const genCodeMutation = useMutation({
    mutationFn: () => deviceApi.generateCode(genEmpId, genName),
    onSuccess: code => setCodeModal(code),
    onError: () => toast.error('Failed to generate code'),
  })

  const revokeMutation = useMutation({
    mutationFn: deviceApi.revoke,
    onSuccess: () => { toast.success('Device revoked'); qc.invalidateQueries({ queryKey: ['devices'] }) },
    onError: () => toast.error('Revoke failed'),
  })

  return (
    <div className="p-6 max-w-5xl mx-auto">
      <h1 className="text-2xl font-bold text-gray-900 mb-6">Devices</h1>

      {/* Generate registration code */}
      <div className="bg-white border border-gray-200 rounded-xl p-5 mb-6">
        <h3 className="font-semibold text-gray-800 mb-3">Register New Device</h3>
        <div className="flex gap-3 flex-wrap">
          <select
            className="border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-brand-500"
            value={genEmpId}
            onChange={e => setGenEmpId(e.target.value)}
          >
            <option value="">Select employee…</option>
            {(employees?.items ?? []).map(e => (
              <option key={e.id} value={e.id}>{e.full_name}</option>
            ))}
          </select>
          <input
            placeholder="Device name (e.g. Samsung S24)"
            value={genName}
            onChange={e => setGenName(e.target.value)}
            className="border border-gray-300 rounded-lg px-3 py-2 text-sm flex-1 focus:outline-none focus:ring-2 focus:ring-brand-500"
          />
          <button
            disabled={!genEmpId || !genName || genCodeMutation.isPending}
            onClick={() => genCodeMutation.mutate()}
            className="flex items-center gap-2 bg-brand-500 hover:bg-brand-600 disabled:opacity-50 text-white text-sm px-4 py-2 rounded-lg"
          >
            <QrCode size={16} /> Generate Code
          </button>
        </div>

        {codeModal && (
          <div className="mt-4 p-4 bg-green-50 border border-green-200 rounded-lg">
            <p className="text-sm text-green-800 font-medium mb-1">Share this code with the employee:</p>
            <p className="font-mono text-3xl font-bold text-green-900 tracking-widest">{codeModal.registration_code}</p>
            <p className="text-xs text-green-700 mt-1">
              Expires: {format(new Date(codeModal.expires_at), 'dd MMM yyyy HH:mm')} · Employee: {codeModal.employee_name}
            </p>
            <button onClick={() => setCodeModal(null)} className="text-xs text-green-600 mt-2 hover:underline">Dismiss</button>
          </div>
        )}
      </div>

      {isLoading ? (
        <div className="flex justify-center py-16"><Spinner /></div>
      ) : (
        <div className="bg-white border border-gray-200 rounded-xl overflow-hidden">
          <table className="w-full text-sm">
            <thead className="bg-gray-50 border-b border-gray-200">
              <tr className="text-left text-xs font-medium text-gray-500 uppercase">
                <th className="px-4 py-3">Device</th>
                <th className="px-4 py-3">Employee</th>
                <th className="px-4 py-3">Model</th>
                <th className="px-4 py-3">Android</th>
                <th className="px-4 py-3">Status</th>
                <th className="px-4 py-3">Last Seen</th>
                <th className="px-4 py-3 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-gray-100">
              {(data?.items ?? []).map((dev: Device) => (
                <tr key={dev.id} className="hover:bg-gray-50">
                  <td className="px-4 py-3 font-medium text-gray-900">{dev.device_name}</td>
                  <td className="px-4 py-3 text-gray-600">{dev.employee_name ?? '—'}</td>
                  <td className="px-4 py-3 text-gray-600">{dev.model ?? '—'}</td>
                  <td className="px-4 py-3 text-gray-600">{dev.android_version ?? '—'}</td>
                  <td className="px-4 py-3">
                    <Badge label={dev.is_active ? 'Active' : 'Revoked'} variant={dev.is_active ? 'green' : 'red'} />
                  </td>
                  <td className="px-4 py-3 text-gray-500 text-xs">
                    {dev.last_seen_at ? format(new Date(dev.last_seen_at), 'dd MMM HH:mm') : '—'}
                  </td>
                  <td className="px-4 py-3 text-right">
                    {dev.is_active && (
                      <button
                        onClick={() => { if (confirm('Revoke device?')) revokeMutation.mutate(dev.id) }}
                        className="p-1.5 text-gray-400 hover:text-red-600"
                      >
                        <Trash2 size={15} />
                      </button>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  )
}
