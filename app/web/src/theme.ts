import { createTheme } from '@mui/material/styles'

export const makeTheme = (mode: 'light' | 'dark') =>
  createTheme({
    palette: {
      mode,
      primary: { main: '#17324d' },
      secondary: { main: '#d97706' },
      success: { main: '#176b4d' },
      background: mode === 'light' ? { default: '#f4f7f9', paper: '#ffffff' } : undefined,
    },
    shape: { borderRadius: 14 },
    typography: {
      fontFamily: 'Inter, ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif',
      h1: { fontWeight: 800, letterSpacing: '-0.035em' },
      h2: { fontWeight: 750, letterSpacing: '-0.025em' },
      h3: { fontWeight: 750 },
      button: { fontWeight: 700, textTransform: 'none' },
    },
    components: {
      MuiCard: { styleOverrides: { root: { border: '1px solid', borderColor: 'rgba(100,116,139,.16)' } } },
      MuiButton: { defaultProps: { disableElevation: true }, styleOverrides: { root: { minHeight: 42 } } },
    },
  })
