import { useEffect, useMemo, useState } from 'react'
import { CssBaseline, ThemeProvider } from '@mui/material'
import { BrowserRouter, Route, Routes } from 'react-router-dom'
import { Shell } from './components'
import { DashboardPage, AnalyzePage, LandingPage, NotFoundPage } from './pages'
import { PrivacyPage, TermsPage } from './legal_pages'
import { makeTheme } from './theme'

export default function App() {
  const [mode, setMode] = useState<'light' | 'dark'>(() => {
    try {
      const savedMode = localStorage.getItem('theme')
      if (savedMode === 'light' || savedMode === 'dark') return savedMode
    } catch {
      // Storage can be unavailable in privacy-focused browser contexts.
    }
    return window.matchMedia?.('(prefers-color-scheme: dark)').matches ? 'dark' : 'light'
  })
  const theme = useMemo(() => makeTheme(mode), [mode])

  useEffect(() => {
    document.documentElement.style.colorScheme = mode
    document.querySelector('meta[name="theme-color"]')?.setAttribute(
      'content',
      mode === 'dark' ? '#091521' : '#17324d',
    )
  }, [mode])

  const toggle = () => setMode(current => {
    const next = current === 'light' ? 'dark' : 'light'
    try {
      localStorage.setItem('theme', next)
    } catch {
      // Theme switching should still work when persistence is unavailable.
    }
    return next
  })
  return <ThemeProvider theme={theme}><CssBaseline/><BrowserRouter><Routes><Route element={<Shell mode={mode} toggleMode={toggle}/>}><Route index element={<LandingPage/>}/><Route path="dashboard" element={<DashboardPage/>}/><Route path="analyze" element={<AnalyzePage/>}/><Route path="privacy" element={<PrivacyPage/>}/><Route path="terms" element={<TermsPage/>}/><Route path="*" element={<NotFoundPage/>}/></Route></Routes></BrowserRouter></ThemeProvider>
}
