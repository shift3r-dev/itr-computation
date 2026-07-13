import { createTheme } from '@mui/material/styles'

export const makeTheme = (mode: 'light' | 'dark') =>
  createTheme({
    palette: {
      mode,
      primary: { main: mode === 'light' ? '#17324d' : '#78a9d1' },
      secondary: { main: mode === 'light' ? '#d97706' : '#f2a640' },
      success: { main: mode === 'light' ? '#176b4d' : '#45b88a' },
      background: mode === 'light'
        ? { default: '#f4f7f9', paper: '#ffffff' }
        : { default: '#091521', paper: '#102231' },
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
      MuiCssBaseline: {
        styleOverrides: {
          body: { transition: 'background-color 180ms ease, color 180ms ease' },
        },
      },
      MuiCard: {
        styleOverrides: {
          root: {
            border: '1px solid',
            borderColor: mode === 'light' ? 'rgba(100,116,139,.16)' : 'rgba(148,163,184,.18)',
            backgroundImage: 'none',
          },
        },
      },
      MuiButton: { defaultProps: { disableElevation: true }, styleOverrides: { root: { minHeight: 42 } } },
    },
  })
