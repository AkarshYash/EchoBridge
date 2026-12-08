import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { employeeApi } from '../services/api'
import Spinner from '../components/common/Spinner'
import toast from 'react-hot-toast'
import { UserPlus, Trash2, Pencil } from 'lucide-react'
import type { Employee } from '../types'

export default function EmployeesPage() {
  const qc = useQueryClient()
  const [page, setPage] = useState(1)
  const [showAdd, setShowAdd] = useState(false)
  const [form, setForm] = useState({ full_name: '', phone_number: '', department: '', position: '' })

  const { data, isLoading } = useQuery({
    queryKey: ['employees', page],
    queryFn: () => employeeApi.list(page, 20),
  })

  const createMutation = useMutation({
    mutationFn: employeeApi.create,
    onSuccess: () => {
      toast.success('Employee created')
      qc.invalidateQueries({ queryKey: ['employees'] })
      setShowAdd(false)
      setForm({ full_name: '', phone_number: '', department: '', position: '' })
    },
    onError: () => toast.error('Failed to create employee'),
  })

  const deleteMutation = useMutation({
    mutationFn: employeeApi.delete,
    onSuccess: () => { toast.success('Employee deleted'); qc.invalidateQueries({ queryKey: ['employees'] }) },
    onError: () => toast.error('Delete failed'),
  })

  return (
    <div className="p-6 max-w-5xl mx-auto">
      <div className="flex items-center justify-between mb-6">
        <h1 className="text-2xl font-bold text-gray-900">Employees</h1>
        <button
          onClick={() => setShowAdd(true)}
          className="flex items-center gap-2 bg-brand-500 hover:bg-brand-600 text-white text-sm font-medium px-4 py-2 rounded-lg"
        >
          <UserPlus size={16} /> Add Employee
        </button>
      </div>

      {/* Add form */}
      {showAdd && (
        <div className="bg-white border border-gray-200 rounded-xl p-5 mb-6 space-y-3">
          <h3 className="font-semibold text-gray-800">New Employee</h3>
          <div className="grid grid-cols-2 gap-3">
            {(['full_name', 'phone_number', 'department', 'position'] as const).map(k => (
              <input
                key={k}
                placeholder={k.replace('_', ' ')}
                value={form[k]}
                onChange={e => setForm(f => ({ ...f, [k]: e.target.value }))}
                className="border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-brand-500"
              />
            ))}
          </div>
          <div className="flex gap-2">
            <button
              onClick={() => createMutation.mutate(form)}
              disabled={!form.full_name || createMutation.isPending}
              className="bg-brand-500 hover:bg-brand-600 disabled:opacity-50 text-white text-sm px-4 py-1.5 rounded-lg"
            >
              Save
            </button>
            <button onClick={() => setShowAdd(false)} className="text-sm text-gray-500 hover:text-gray-700 px-4 py-1.5">
              Cancel
            </button>
          </div>
        </div>
      )}

      {isLoading ? (
        <div className="flex justify-center py-16"><Spinner /></div>
      ) : (
        <div className="bg-white border border-gray-200 rounded-xl overflow-hidden">
          <table className="w-full text-sm">
            <thead className="bg-gray-50 border-b border-gray-200">
              <tr className="text-left text-xs font-medium text-gray-500 uppercase">
                <th className="px-4 py-3">Name</th>
                <th className="px-4 py-3">Phone</th>
                <th className="px-4 py-3">Department</th>
                <th className="px-4 py-3">Position</th>
                <th className="px-4 py-3 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-gray-100">
              {(data?.items ?? []).map((emp: Employee) => (
                <tr key={emp.id} className="hover:bg-gray-50">
                  <td className="px-4 py-3 font-medium text-gray-900">{emp.full_name ?? '—'}</td>
                  <td className="px-4 py-3 font-mono text-gray-600">{emp.phone_number ?? '—'}</td>
                  <td className="px-4 py-3 text-gray-600">{emp.department ?? '—'}</td>
                  <td className="px-4 py-3 text-gray-600">{emp.position ?? '—'}</td>
                  <td className="px-4 py-3 text-right">
                    <button
                      onClick={() => { if (confirm('Delete employee?')) deleteMutation.mutate(emp.id) }}
                      className="p-1.5 text-gray-400 hover:text-red-600"
                    >
                      <Trash2 size={15} />
                    </button>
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
