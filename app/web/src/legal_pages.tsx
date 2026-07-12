import { Alert, Card, CardContent, Container, Link, Stack, Typography } from '@mui/material'
import { legal, legalConfigured } from './legal'

function Heading({ children }: { children: React.ReactNode }) {
  return <Typography variant="h5" component="h2" mt={2}>{children}</Typography>
}

export function PrivacyPage() {
  const privacyLink = `mailto:${legal.privacyEmail}`
  return <Container maxWidth="md" sx={{ py: 6 }}>
    <Typography variant="overline" color="secondary.main" fontWeight={800}>Legal</Typography>
    <Typography variant="h2" mb={1}>Privacy policy</Typography>
    <Typography color="text.secondary" mb={4}>Effective {legal.effectiveDate}</Typography>
    {!legalConfigured && <Alert severity="warning" sx={{ mb: 3 }}>Publisher and hosting information must be configured before publication.</Alert>}
    <Card><CardContent sx={{ p: { xs: 3, md: 5 } }}><Stack spacing={2}>
      <Typography><strong>{legal.publisher}</strong>, based in {legal.country}, operates ITR Computation. Privacy contact: <Link href={privacyLink}>{legal.privacyEmail}</Link>.</Typography>
      <Alert severity="info">ITR Computation is an independent utility. It is not affiliated with or endorsed by the Income Tax Department of India and does not file income tax returns.</Alert>
      <Heading>No user accounts</Heading>
      <Typography>The website and Android application can be used without registration, sign-in or a user account. The service does not currently provide cloud history or persistent saved-report storage.</Typography>
      <Heading>Information processed</Heading>
      <Typography>When you select an ITR JSON, the service may temporarily process the taxpayer's name, PAN and other government identifiers, date of birth, address, employment information, income, deductions, losses, tax credits, bank-account information and other values present in that return.</Typography>
      <Heading>Purpose</Heading>
      <Typography>Information is used only to validate the selected return, display a masked preview, generate the requested computation PDF, prevent abuse and respond to support requests. The application does not sell ITR information and does not use it for advertising or profiling.</Typography>
      <Heading>Uploads and retention</Heading>
      <Typography>ITR JSON uploads are read for the active request and are not stored by the application. Generated PDFs are returned directly to the user and are not retained by the backend. Any PDF explicitly downloaded or shared by the user remains on the user's device or chosen destination.</Typography>
      <Heading>Infrastructure</Heading>
      <Typography>The API is hosted on Render in Oregon, United States (US West), and the public website is delivered through Vercel. No production account database or PDF object store is currently used. Hosting providers may process limited network and operational metadata under their own security and data-processing terms.</Typography>
      <Heading>Security</Heading>
      <Typography>Production traffic uses HTTPS. The application applies upload-size limits, schema validation, no-store response headers, restricted browser origins, rate limiting and masked PAN/bank details outside generated reports. No internet service can guarantee absolute security.</Typography>
      <Heading>Local device data</Heading>
      <Typography>The Android application uses the system file picker and does not request broad storage access. A generated PDF may remain in application cache until replaced or cleared, and any copy saved or shared by the user remains under that user's control.</Typography>
      <Heading>Requests and deletion</Heading>
      <Typography>Because no account or backend copy of the uploaded return is retained, there is normally no account or stored report to delete. Privacy questions or requests concerning operational records may be sent to <Link href={privacyLink}>{legal.privacyEmail}</Link>.</Typography>
      <Heading>Changes</Heading>
      <Typography>This policy will be updated before accounts, pricing, analytics, persistent history or other data-handling features are introduced. Material changes will be reflected by a new effective date.</Typography>
    </Stack></CardContent></Card>
  </Container>
}

export function TermsPage() {
  return <Container maxWidth="md" sx={{ py: 6 }}>
    <Typography variant="overline" color="secondary.main" fontWeight={800}>Legal</Typography>
    <Typography variant="h2" mb={1}>Terms of use</Typography>
    <Typography color="text.secondary" mb={4}>Effective {legal.effectiveDate}</Typography>
    <Card><CardContent sx={{ p: { xs: 3, md: 5 } }}><Stack spacing={2}>
      <Typography>By using ITR Computation, you agree to these terms with <strong>{legal.publisher}</strong>.</Typography>
      <Heading>Purpose</Heading><Typography>The service converts a user-selected ITR JSON into an informational computation report. It is not an income-tax filing service, government service, audit, legal opinion, tax advice or certificate from a Chartered Accountant.</Typography>
      <Heading>Access</Heading><Typography>The current service is available without an account. Reasonable technical limits may be applied to protect availability. Pricing or account features may be introduced only after the application, policy and store disclosures are updated.</Typography>
      <Heading>Your responsibilities</Heading><Typography>You must have authority to process the uploaded return, keep source files and reports secure, verify every generated value against the filed ITR and supporting records, and obtain professional advice before relying on the report for consequential decisions.</Typography>
      <Heading>Acceptable use</Heading><Typography>You must not upload another person's data without authorization, probe or overload the service, bypass limits, distribute malware, reverse engineer security controls, or use the application for unlawful, deceptive or government-impersonation purposes.</Typography>
      <Heading>Availability and accuracy</Heading><Typography>Tax schemas and laws change. The service may be unavailable or may not recognize every optional or future schedule. Reports are provided without a guarantee that they are complete, error-free or suitable for a particular purpose.</Typography>
      <Heading>Liability</Heading><Typography>To the extent permitted by applicable law, {legal.publisher} is not liable for filing decisions, penalties, interest, rejected applications, lost data or indirect losses arising from use of a generated report. Nothing in these terms excludes rights that cannot legally be excluded.</Typography>
      <Heading>Contact</Heading><Typography>Support questions may be sent to <Link href={`mailto:${legal.supportEmail}`}>{legal.supportEmail}</Link>.</Typography>
    </Stack></CardContent></Card>
  </Container>
}
