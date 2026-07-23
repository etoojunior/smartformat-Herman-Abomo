import { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react'
import {
  clearAuthToken,
  getCurrentUser,
  getStoredUser,
  loginUser,
  registerUser,
  setAuthSession,
  normalizeProfilePayload,
} from '../services/api'

const AuthContext = createContext(null)

export function AuthProvider({ children }) {
  const [user, setUser] = useState(() => getStoredUser())
  const [loading, setLoading] = useState(true)
  const [authError, setAuthError] = useState(null)

  const setCurrentUser = useCallback((nextUser) => {
    setUser((oldUser) => {
      if (!nextUser) {
        clearAuthToken()
        return null
      }
      const normalized = normalizeProfilePayload(nextUser, oldUser || {})
      setAuthSession({ user: normalized })
      return normalized
    })
  }, [])

  const refreshUser = useCallback(async () => {
    try {
      const me = await getCurrentUser()
      setCurrentUser(me)
      return me
    } catch (error) {
      clearAuthToken()
      setUser(null)
      throw error
    }
  }, [setCurrentUser])

  useEffect(() => {
    let mounted = true
    const restore = async () => {
      try {
        if (!localStorage.getItem('smartformat-token')) return
        const me = await getCurrentUser()
        if (!mounted) return
        setCurrentUser(me)
      } catch {
        if (!mounted) return
        clearAuthToken()
        setUser(null)
      } finally {
        if (mounted) setLoading(false)
      }
    }
    restore()
    return () => { mounted = false }
  }, [setCurrentUser])

  const login = useCallback(async ({ email, password }) => {
    setAuthError(null)
    const tokenData = await loginUser({ email, password })
    setAuthSession({ token: tokenData.access_token })
    try {
      const me = await getCurrentUser()
      setCurrentUser(me)
      return me
    } catch (error) {
      clearAuthToken()
      setUser(null)
      setAuthError(error.message)
      throw error
    }
  }, [setCurrentUser])

  const register = useCallback(async ({ full_name, email, password }) => {
    setAuthError(null)
    await registerUser({ full_name, email, password })
    return login({ email, password })
  }, [login])

  const logout = useCallback(() => {
    clearAuthToken()
    setUser(null)
  }, [])

  const value = useMemo(() => ({
    user,
    loading,
    authError,
    isAuthenticated: Boolean(user),
    isAdmin: user?.role === 'admin',
    login,
    register,
    logout,
    refreshUser,
    setCurrentUser,
  }), [user, loading, authError, login, register, logout, refreshUser, setCurrentUser])

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}

export function useAuth() {
  const ctx = useContext(AuthContext)
  if (!ctx) throw new Error('useAuth must be used inside AuthProvider')
  return ctx
}
