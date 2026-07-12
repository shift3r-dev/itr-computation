import { useState } from 'react'
import { Alert, Box, Button, Card, CardContent, Container, Divider, Link, Stack, TextField, Typography } from '@mui/material'
import { useMutation } from '@tanstack/react-query'
import { useNavigate } from 'react-router-dom'
import { deleteAccount as requestAccountDeletion } from './api'
import { useAuth } from './auth'
import { cloudHistoryConfigured, legal, legalConfigured } from './legal'

function Heading({ children }: { children: React.ReactNode }) {
  return <Typography variant="h5" component="h2" mt={2}>{children}</Typography>
}

export function PrivacyPage() {
  const privacyLink = legal.privacyEmail ? `mailto:${legal.privacyEmail}` : undefined
  return <Container maxWidth="md" sx={{ py: 6 }}>
    <Typography variant="overline" color="secondary.main" fontWeight={800}>Legal</Typography>
    <Typography variant="h2" mb={1}>Privacy policy</Typography>
    <Typography color="text.secondary" mb={4}>Effective {legal.effectiveDate}</Typography>
    {!legalConfigured && <Alert severity="warning" sx={{ mb: 3 }}>Publication is blocked until the publisher, privacy email, support email and hosting region are configured in Vercel.</Alert>}
    {!cloudHistoryConfigured && <Alert severity="info" sx={{ mb: 3 }}>Persistent database and object storage are not yet configured. Anonymous PDF generation remains available, but cloud history must not be relied on until both services are configured.</Alert>}
    <Card><CardContent sx={{ p: { xs: 3, md: 5 } }}><Stack spacing={2}>
      <Typography><strong>{legal.publisher}</strong>, based in {legal.country}, operates ITR Computation. Privacy contact: {privacyLink ? <Link href={privacyLink}>{legal.privacyEmail}</Link> : 'not configured'}.</Typography>
      <Alert severity="info">ITR Computation is an independent utility. It is not affiliated with or endorsed by the Income Tax Department of India and does not file income tax returns.</Alert>

      <Heading>Information processed</Heading>
      <Typography>When you select an ITR JSON, the service may process the taxpayer's name, PAN and other government identifiers, date of birth, address, employment information, income, deductions, losses, tax credits, bank-account information and other values present in that return. Account users additionally provide a display name, email address and password-derived authentication record.</Typography>

      <Heading>Why information is used</Heading>
      <Typography>Information is used only to validate the selected return, show a masked preview, generate the requested computation PDF, provide explicitly requested saved-report history, secure an account, prevent abuse and respond to support or deletion requests. The application does not sell ITR information and does not use it for advertising or profiling.</Typography>

      <Heading>Uploads and retention</Heading>
      <Typography>Anonymous ITR JSON uploads are read for the active request and are not stored by the application. Generated PDFs are returned to the user and are not retained by default. If an authenticated user explicitly enables “Save to history,” the PDF is kept in private object storage and limited metadata is kept in the database until the user deletes that report or account. Refresh sessions expire after the configured session period or are removed on account deletion.</Typography>

      <Heading>Storage and service providers</Heading>
      <Typography>The service uses Render for the API and Vercel for the public website. Production delivery is configured for {legal.hostingRegion}. Database provider: {legal.databaseProvider}. Private PDF object-storage provider: {legal.objectStorageProvider}. Providers process information only to operate the service under their respective data-processing and security terms.</Typography>

      <Heading>Security</Heading>
      <Typography>Production traffic uses HTTPS. The application applies upload-size limits, schema validation, no-store response headers, restricted browser origins, rate limiting, password hashing, short-lived access tokens and masked PAN/bank details outside generated reports. Saved PDFs use private object storage with server-side encryption. No internet service can guarantee absolute security.</Typography>

      <Heading>Deletion and user choices</Heading>
      <Typography>Individual saved reports can be deleted from history. Account holders can permanently delete their account, saved PDFs, sessions, feedback and computation metadata from the <Link href="/delete-account">account deletion page</Link>. A person unable to sign in may request deletion by emailing {privacyLink ? <Link href={privacyLink}>{legal.privacyEmail}</Link> : 'the configured privacy address'} from the registered email address.</Typography>

      <Heading>Local device data</Heading>
      <Typography>The Android application uses the system file picker and does not request broad storage access. A generated PDF may remain in application cache until replaced or cleared, and any copy explicitly saved or shared by the user remains under that user's control.</Typography>

      <Heading>Changes and contact</Heading>
      <Typography>This policy may be updated when the service, providers or legal requirements change. Material changes will be reflected by a new effective date. Questions may be sent to {privacyLink ? <Link href={privacyLink}>{legal.privacyEmail}</Link> : 'the privacy contact once configured'}.</Typography>
    </Stack></CardContent></Card>
  </Container>
}

export function TermsPage() {
  const supportLink = legal.supportEmail ? `mailto:${legal.supportEmail}` : undefined
  return <Container maxWidth="md" sx={{ py: 6 }}>
    <Typography variant="overline" color="secondary.main" fontWeight={800}>Legal</Typography>
    <Typography variant="h2" mb={1}>Terms of use</Typography>
    <Typography color="text.secondary" mb={4}>Effective {legal.effectiveDate}</Typography>
    <Card><CardContent sx={{ p: { xs: 3, md: 5 } }}><Stack spacing={2}>
      <Typography>By using ITR Computation, you agree to these terms with <strong>{legal.publisher}</strong>.</Typography>
      <Heading>Purpose</Heading><Typography>The service converts a user-selected ITR JSON into an informational computation report. It is not an income-tax filing service, government service, audit, legal opinion, tax advice or certificate from a Chartered Accountant.</Typography>
      <Heading>Your responsibilities</Heading><Typography>You must have authority to process the uploaded return, keep source files and reports secure, verify every generated value against the filed ITR and supporting records, and obtain professional advice before relying on the report for tax, lending, immigration or other consequential decisions.</Typography>
      <Heading>Acceptable use</Heading><Typography>You must not upload another person's data without authorization, probe or overload the service, bypass limits, distribute malware, reverse engineer security controls, or use the application for unlawful, deceptive or government-impersonation purposes.</Typography>
      <Heading>Availability and accuracy</Heading><Typography>Tax schemas and laws change. The service may be unavailable or may not recognize every optional or future schedule. Reports are provided without a guarantee that they are complete, error-free or suitable for a particular purpose.</Typography>
      <Heading>Liability</Heading><Typography>To the extent permitted by applicable law, {legal.publisher} is not liable for filing decisions, penalties, interest, rejected applications, lost data or indirect losses arising from use of a generated report. Nothing in these terms excludes rights that cannot legally be excluded.</Typography>
      <Heading>Contact</Heading><Typography>Support questions may be sent to {supportLink ? <Link href={supportLink}>{legal.supportEmail}</Link> : 'the support address once configured'}.</Typography>
    </Stack></CardContent></Card>
  </Container>
}

export function DeleteAccountPage() {
  const auth = useAuth()
  const navigate = useNavigate()
  const [confirmation, setConfirmation] = useState('')
  const deletion = useMutation({
    mutationFn: requestAccountDeletion,
    onSuccess: () => {
      auth.logout()
      navigate('/')
    },
  })
  const requestLink = legal.privacyEmail
    ? `mailto:${legal.privacyEmail}?subject=${encodeURIComponent('ITR Computation account deletion request')}`
    : undefined
  return <Container maxWidth="sm" sx={{ py: 8 }}>
    <Typography variant="h2" mb={2}>Delete your account</Typography>
    <Typography color="text.secondary" mb={4}>This permanently removes the account, saved computation PDFs, report metadata, refresh sessions and feedback associated with the account.</Typography>
    <Alert severity="warning" sx={{ mb: 3 }}>Deletion cannot be undone. Files that you previously downloaded or shared are not controlled by this service.</Alert>
    {auth.authenticated ? <Card><CardContent sx={{ p: 4 }}><Stack spacing={2}>
      <Typography>Type <strong>DELETE</strong> to confirm permanent deletion.</Typography>
      <TextField label="Confirmation" value={confirmation} onChange={event => setConfirmation(event.target.value)} />
      {deletion.isError && <Alert severity="error">{String((deletion.error as any)?.response?.data?.detail || 'Account deletion failed. Please retry.')}</Alert>}
      <Button color="error" variant="contained" disabled={confirmation !== 'DELETE' || deletion.isPending} onClick={() => deletion.mutate()}>{deletion.isPending ? 'Deleting…' : 'Permanently delete account'}</Button>
    </Stack></CardContent></Card> : <Card><CardContent sx={{ p: 4 }}><Stack spacing={2}>
      <Typography>Sign in to delete the account immediately. If you cannot sign in, request deletion from the email address registered to the account.</Typography>
      <Button href="/login" variant="contained">Sign in</Button>
      <Divider>or</Divider>
      <Button href={requestLink} disabled={!requestLink} variant="outlined">Email a deletion request</Button>
    </Stack></CardContent></Card>}
    <Box mt={3}><Typography variant="body2" color="text.secondary">Privacy contact: {legal.privacyEmail || 'not configured'}</Typography></Box>
  </Container>
}
