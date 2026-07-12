import { createContext, useContext, useEffect, useMemo, useState, type PropsWithChildren } from 'react'
import { login as loginRequest, setAccessToken, signup as signupRequest } from './api'

type AuthValue = {
  authenticated: boolean
  login: (email: string, password: string) => Promise<void>
  signup: (email: string, name: string, password: string) => Promise<void>
  logout: () => void
}

const AuthContext = createContext<AuthValue | null>(null)

export function AuthProvider({ children }: PropsWithChildren) {
  const [accessToken, setToken] = useState<string | undefined>(() => sessionStorage.getItem('access_token') || undefined)
  useEffect(() => {
    setAccessToken(accessToken)
  }, [accessToken])

  const save = (access: string, refresh: string) => {
    sessionStorage.setItem('access_token', access)
    sessionStorage.setItem('refresh_token', refresh)
    setAccessToken(access)
    setToken(access)
  }
  const value = useMemo<AuthValue>(() => ({
    authenticated: Boolean(accessToken),
    login: async (email, password) => {
      const tokens = await loginRequest(email, password)
      save(tokens.access_token, tokens.refresh_token)
    },
    signup: async (email, name, password) => {
      const tokens = await signupRequest(email, name, password)
      save(tokens.access_token, tokens.refresh_token)
    },
    logout: () => {
      sessionStorage.removeItem('access_token')
      sessionStorage.removeItem('refresh_token')
      setAccessToken()
      setToken(undefined)
    },
  }), [accessToken])
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}

export function useAuth() {
  const value = useContext(AuthContext)
  if (!value) throw new Error('AuthProvider is missing')
  return value
}
