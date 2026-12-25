/* oxlint-disable react/set-state-in-effect, react/only-export-components */
import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
  type ReactNode,
} from 'react'
import { apiRequest } from '../lib/api'
import type { Diet, UserProfile } from '../types'

interface AuthContextValue {
  token: string | null
  user: UserProfile | null
  loading: boolean
  login: (email: string, password: string) => Promise<void>
  register: (payload: RegisterPayload) => Promise<void>
  evalToken: (payload: EvalPayload) => Promise<void>
  logout: () => void
  refreshUser: () => Promise<void>
}

interface RegisterPayload {
  email: string
  password: string
  full_name: string
  diet: Diet
  allergens: string[]
  default_budget: number
  city: string
}

interface EvalPayload {
  diet: Diet
  allergens: string[]
  city: string
  budget: number
}

const AuthContext = createContext<AuthContextValue | null>(null)

export function AuthProvider({ children }: { children: ReactNode }) {
  const [token, setToken] = useState<string | null>(() =>
    localStorage.getItem('twiggy_token'),
  )
  const [user, setUser] = useState<UserProfile | null>(null)
  const [loading, setLoading] = useState(true)

  const refreshUser = useCallback(async () => {
    if (!token) {
      setUser(null)
      setLoading(false)
      return
    }
    try {
      const profile = await apiRequest<UserProfile>(
        '/api/users/me',
        {},
        token,
      )
      setUser(profile)
    } catch {
      localStorage.removeItem('twiggy_token')
      setToken(null)
      setUser(null)
    } finally {
      setLoading(false)
    }
  }, [token])

  useEffect(() => {
    void refreshUser()
  }, [refreshUser])

  const saveToken = (nextToken: string) => {
    localStorage.setItem('twiggy_token', nextToken)
    setToken(nextToken)
  }

  const login = async (email: string, password: string) => {
    const response = await apiRequest<{ token: string }>('/api/auth/login', {
      method: 'POST',
      body: JSON.stringify({ email, password }),
    })
    saveToken(response.token)
  }

  const register = async (payload: RegisterPayload) => {
    const response = await apiRequest<{ token: string }>(
      '/api/auth/register',
      {
        method: 'POST',
        body: JSON.stringify(payload),
      },
    )
    saveToken(response.token)
  }

  const evalToken = async (payload: EvalPayload) => {
    const response = await apiRequest<{ token: string }>('/api/eval/token', {
      method: 'POST',
      body: JSON.stringify(payload),
    })
    saveToken(response.token)
  }

  const logout = () => {
    localStorage.removeItem('twiggy_token')
    setToken(null)
    setUser(null)
  }

  const value = useMemo(
    () => ({
      token,
      user,
      loading,
      login,
      register,
      evalToken,
      logout,
      refreshUser,
    }),
    [token, user, loading, refreshUser],
  )

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}

export function useAuth() {
  const context = useContext(AuthContext)
  if (!context) throw new Error('useAuth must be used inside AuthProvider')
  return context
}
