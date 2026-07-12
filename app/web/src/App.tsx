import { useMemo, useState } from 'react'
import { CssBaseline, ThemeProvider } from '@mui/material'
import { BrowserRouter, Route, Routes } from 'react-router-dom'
import { Shell } from './components'
import { DashboardPage, AnalyzePage, LandingPage, NotFoundPage } from './pages'
import { PrivacyPage, TermsPage } from './legal_pages'
import { makeTheme } from './theme'

export default function App() {
  const [mode,setMode]=useState<'light'|'dark'>(()=>(localStorage.getItem('theme')==='dark'?'dark':'light'))
  const theme=useMemo(()=>makeTheme(mode),[mode])
  const toggle=()=>setMode(current=>{const next=current==='light'?'dark':'light';localStorage.setItem('theme',next);return next})
  return <ThemeProvider theme={theme}><CssBaseline/><BrowserRouter><Routes><Route element={<Shell mode={mode} toggleMode={toggle}/>}><Route index element={<LandingPage/>}/><Route path="dashboard" element={<DashboardPage/>}/><Route path="analyze" element={<AnalyzePage/>}/><Route path="privacy" element={<PrivacyPage/>}/><Route path="terms" element={<TermsPage/>}/><Route path="*" element={<NotFoundPage/>}/></Route></Routes></BrowserRouter></ThemeProvider>
}
