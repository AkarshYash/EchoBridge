import { create } from 'zustand'
import { persist } from 'zustand/middleware'
import type { User } from '../types'
import { authApi, tokens } from '../services/api'

interface AuthState {
  user: User | null
  isLoading: boolean
  error: string | null
  login: (email: string, password: string) => Promise<void>
  logout: () => Promise<void>
  loadUser: () => Promise<void>
}

export const useAuth = create<AuthState>()(
  persist(
    (set) => ({
      user: null,
      isLoading: false,
      error: null,

      login: async (email, password) => {
        set({ isLoading: true, error: null })
        try {
          const data = await authApi.login(email, password)
          set({ user: data.user, isLoading: false })
        } catch (err: unknown) {
          const msg = (err as { response?: { data?: { detail?: string } } })
            ?.response?.data?.detail ?? 'Login failed'
          set({ error: msg, isLoading: false })
          throw err
        }
      },

      logout: async () => {
        await authApi.logout()
        set({ user: null })
      },

      loadUser: async () => {
        if (!tokens.getAccess()) return
        try {
          const user = await authApi.me()
          set({ user })
        } catch {
          set({ user: null })
          tokens.clear()
        }
      },
    }),
    { name: 'ctt-auth', partialize: (state) => ({ user: state.user }) }
  )
)

export const isAdmin = (user: User | null) =>
  user?.role === 'org_admin' || user?.role === 'super_admin'
