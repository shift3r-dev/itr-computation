import { useEffect, useState } from 'react'
import { DarkModeOutlined, InstallMobileOutlined, LightModeOutlined, LockOutlined } from '@mui/icons-material'
import { AppBar, Box, Button, Chip, Container, IconButton, Link, Stack, Toolbar, Tooltip, Typography } from '@mui/material'
import { Link as RouterLink, Outlet } from 'react-router-dom'
import { legal } from './legal'

export function Brand() {
  return <Stack direction="row" spacing={1.2} alignItems="center"><Box sx={{ width: 35, height: 35, borderRadius: 2.5, bgcolor: 'secondary.main', display: 'grid', placeItems: 'center', color: 'white', fontWeight: 900 }}>IT</Box><Box><Typography fontWeight={850} lineHeight={1}>ITR Desk</Typography><Typography variant="caption" color="text.secondary">Professional tax reports</Typography></Box></Stack>
}

interface BeforeInstallPromptEvent extends Event {
  prompt: () => Promise<void>
  userChoice: Promise<{ outcome: 'accepted' | 'dismissed'; platform: string }>
}

export function Shell({ mode, toggleMode }: { mode: 'light' | 'dark'; toggleMode: () => void }) {
  const [installPrompt, setInstallPrompt] = useState<BeforeInstallPromptEvent | null>(null)

  useEffect(() => {
    const capturePrompt = (event: Event) => {
      event.preventDefault()
      setInstallPrompt(event as BeforeInstallPromptEvent)
    }
    const clearPrompt = () => setInstallPrompt(null)

    window.addEventListener('beforeinstallprompt', capturePrompt)
    window.addEventListener('appinstalled', clearPrompt)
    return () => {
      window.removeEventListener('beforeinstallprompt', capturePrompt)
      window.removeEventListener('appinstalled', clearPrompt)
    }
  }, [])

  const installApp = async () => {
    if (!installPrompt) return
    await installPrompt.prompt()
    await installPrompt.userChoice
    setInstallPrompt(null)
  }

  return <Box minHeight="100vh"><AppBar position="sticky" color="inherit" elevation={0} sx={{ borderBottom: 1, borderColor: 'divider', backdropFilter: 'blur(16px)', bgcolor: mode === 'light' ? 'rgba(255,255,255,.88)' : 'rgba(9,21,33,.88)' }}><Container maxWidth="xl"><Toolbar disableGutters sx={{ gap: { xs: .75, sm: 2 } }}><Brand/><Box flex={1}/><Stack direction="row" spacing={.5} sx={{ display: { xs: 'none', md: 'flex' } }}><Button component={RouterLink} to="/dashboard" color="inherit">How it works</Button><Button component={RouterLink} to="/analyze" color="inherit">New computation</Button></Stack>{installPrompt && <><Tooltip title="Install ITR Desk"><IconButton onClick={installApp} aria-label="Install ITR Desk" sx={{ display: { xs: 'inline-flex', sm: 'none' } }}><InstallMobileOutlined/></IconButton></Tooltip><Button onClick={installApp} startIcon={<InstallMobileOutlined/>} color="inherit" sx={{ display: { xs: 'none', sm: 'inline-flex' } }}>Install</Button></>}<IconButton onClick={toggleMode} aria-label={`Switch to ${mode === 'light' ? 'dark' : 'light'} mode`}>{mode === 'light' ? <DarkModeOutlined/> : <LightModeOutlined/>}</IconButton><Button component={RouterLink} to="/analyze" variant="contained" sx={{ whiteSpace: 'nowrap' }}>Generate PDF</Button></Toolbar></Container></AppBar><Outlet/><Box component="footer" sx={{ borderTop: 1, borderColor: 'divider', py: 5, mt: 8 }}><Container maxWidth="lg"><Stack direction={{ xs: 'column', md: 'row' }} spacing={3} justifyContent="space-between"><Brand/><Stack direction="row" spacing={2}><Link component={RouterLink} to="/privacy">Privacy</Link><Link component={RouterLink} to="/terms">Terms</Link><Link href={`mailto:${legal.supportEmail}`}>Support</Link></Stack><Typography variant="body2" color="text.secondary" maxWidth={520}>This software is an independent utility and is not affiliated with or endorsed by the Income Tax Department of India.</Typography></Stack></Container></Box></Box>
}

export function PrivacyChip() {
  return <Chip icon={<LockOutlined/>} color="success" variant="outlined" label="Processed for this request and not retained"/>
}
