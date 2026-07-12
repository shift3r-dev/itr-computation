import { DarkModeOutlined, LightModeOutlined, LockOutlined } from '@mui/icons-material'
import { AppBar, Box, Button, Chip, Container, IconButton, Link, Stack, Toolbar, Typography } from '@mui/material'
import { Link as RouterLink, Outlet } from 'react-router-dom'
import { useAuth } from './auth'

export function Brand() {
  return <Stack direction="row" spacing={1.2} alignItems="center">
    <Box sx={{ width: 35, height: 35, borderRadius: 2.5, bgcolor: 'secondary.main', display: 'grid', placeItems: 'center', color: 'white', fontWeight: 900 }}>IT</Box>
    <Box><Typography fontWeight={850} lineHeight={1}>ITR Computation</Typography><Typography variant="caption" color="text.secondary">Professional tax reports</Typography></Box>
  </Stack>
}

export function Shell({ mode, toggleMode }: { mode: 'light' | 'dark'; toggleMode: () => void }) {
  const auth = useAuth()
  return <Box minHeight="100vh">
    <AppBar position="sticky" color="inherit" elevation={0} sx={{ borderBottom: 1, borderColor: 'divider', backdropFilter: 'blur(16px)', bgcolor: 'rgba(255,255,255,.88)' }}>
      <Container maxWidth="xl"><Toolbar disableGutters sx={{ gap: 2 }}>
        <Brand /><Box flex={1} />
        <Stack direction="row" spacing={.5} sx={{ display: { xs: 'none', md: 'flex' } }}>
          <Button component={RouterLink} to="/dashboard" color="inherit">Dashboard</Button>
          <Button component={RouterLink} to="/analyze" color="inherit">New computation</Button>
          <Button component={RouterLink} to="/history" color="inherit">History</Button>
        </Stack>
        <IconButton onClick={toggleMode} aria-label="Toggle theme">{mode === 'light' ? <DarkModeOutlined /> : <LightModeOutlined />}</IconButton>
        {auth.authenticated ? <Button onClick={auth.logout} variant="outlined">Sign out</Button> : <Button component={RouterLink} to="/login" variant="contained">Sign in</Button>}
      </Toolbar></Container>
    </AppBar>
    <Outlet />
    <Box component="footer" sx={{ borderTop: 1, borderColor: 'divider', py: 5, mt: 8 }}><Container maxWidth="lg">
      <Stack direction={{ xs: 'column', md: 'row' }} spacing={3} justifyContent="space-between"><Brand /><Stack direction="row" spacing={2} flexWrap="wrap"><Link component={RouterLink} to="/privacy">Privacy</Link><Link component={RouterLink} to="/terms">Terms</Link><Link component={RouterLink} to="/delete-account">Delete account</Link></Stack><Typography variant="body2" color="text.secondary" maxWidth={520}>This software is an independent utility and is not affiliated with or endorsed by the Income Tax Department of India.</Typography></Stack>
    </Container></Box>
  </Box>
}

export function PrivacyChip() {
  return <Chip icon={<LockOutlined />} color="success" variant="outlined" label="JSON deleted after processing by default" />
}
