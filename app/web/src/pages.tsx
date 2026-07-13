import { useState } from 'react'
import {
  AssessmentOutlined,
  AutoAwesomeOutlined,
  CloudUploadOutlined,
  DescriptionOutlined,
  DownloadOutlined,
  ShieldOutlined,
  SpeedOutlined,
  TrendingUpOutlined,
} from '@mui/icons-material'
import {
  Alert,
  Box,
  Button,
  Card,
  CardContent,
  Chip,
  CircularProgress,
  Container,
  Grid,
  LinearProgress,
  MenuItem,
  Stack,
  TextField,
  Typography,
} from '@mui/material'
import { useMutation } from '@tanstack/react-query'
import { Link as RouterLink } from 'react-router-dom'
import { generatePdf, inspectFile } from './api'
import { PrivacyChip } from './components'
import type { ReturnInspection } from './types'

const money = (value: string) => new Intl.NumberFormat('en-IN', {
  style: 'currency', currency: 'INR', maximumFractionDigits: 0,
}).format(Number(value || 0))

export function LandingPage() {
  const features = [
    [ShieldOutlined, 'Private by default', 'The selected JSON is processed for the active request and is not retained.'],
    [AssessmentOutlined, 'Schema-aware', 'Official schemas support validation, with tolerant extraction for evolving utility versions.'],
    [AutoAwesomeOutlined, 'Professional presentation', 'A4 covers, summaries, schedules, tax credits, business income and page-safe tables.'],
  ] as const
  return <>
    <Box sx={{ background: 'radial-gradient(circle at 80% 10%, rgba(217,119,6,.25), transparent 30%), linear-gradient(145deg,#10283d,#1d4562)', color: 'white', py: { xs: 9, md: 15 } }}>
      <Container maxWidth="lg"><Grid container spacing={6} alignItems="center">
        <Grid size={{ xs: 12, md: 7 }}><Stack spacing={3}>
          <Chip label="ITR-1 • ITR-2 • ITR-3 • ITR-4" sx={{ alignSelf: 'flex-start', bgcolor: 'rgba(255,255,255,.12)', color: 'white' }} />
          <Typography variant="h1" fontSize={{ xs: 44, md: 68 }} lineHeight={1.03}>Tax computation reports that feel professionally prepared.</Typography>
          <Typography fontSize={19} color="rgba(255,255,255,.75)" maxWidth={680}>Upload the JSON downloaded from the e-Filing portal, review masked details and generate a polished computation PDF. No account is required.</Typography>
          <Stack direction={{ xs: 'column', sm: 'row' }} spacing={2}><Button component={RouterLink} to="/analyze" variant="contained" color="secondary" size="large">Analyze ITR JSON</Button><Button component={RouterLink} to="/dashboard" variant="outlined" size="large" sx={{ color: 'white', borderColor: 'rgba(255,255,255,.45)' }}>How it works</Button></Stack>
          <PrivacyChip />
        </Stack></Grid>
        <Grid size={{ xs: 12, md: 5 }}><Card sx={{ bgcolor: 'background.paper', color: 'text.primary', p: 1 }}><CardContent><Stack spacing={2}><Typography variant="overline" color="secondary.main" fontWeight={800}>Computation overview</Typography>{[['Gross total income','₹12,84,500'],['Deductions','₹1,50,000'],['Total tax liability','₹86,320'],['Refund due','₹14,680']].map(([label,value],index)=><Box key={label} sx={{ p:2,borderRadius:2,bgcolor:index===3?'success.main':'action.hover',color:index===3?'success.contrastText':'text.primary' }}><Typography variant="caption" color={index===3?'inherit':'text.secondary'}>{label}</Typography><Typography variant="h5" fontWeight={800}>{value}</Typography></Box>)}</Stack></CardContent></Card></Grid>
      </Grid></Container>
    </Box>
    <Container maxWidth="lg" sx={{ py: 10 }}><Typography variant="h2" textAlign="center" mb={6}>Built for confidence at every step</Typography><Grid container spacing={3}>{features.map(([Icon,title,text])=><Grid key={title} size={{xs:12,md:4}}><Card sx={{height:'100%'}}><CardContent sx={{p:4}}><Icon color="secondary" fontSize="large"/><Typography variant="h5" mt={2} mb={1}>{title}</Typography><Typography color="text.secondary">{text}</Typography></CardContent></Card></Grid>)}</Grid></Container>
  </>
}

function Stat({ title, value, icon }: { title: string; value: string; icon: React.ReactNode }) {
  return <Card><CardContent><Stack direction="row" justifyContent="space-between"><Box><Typography color="text.secondary" variant="body2">{title}</Typography><Typography variant="h4" fontWeight={800} mt={1}>{value}</Typography></Box><Box color="secondary.main">{icon}</Box></Stack></CardContent></Card>
}

export function DashboardPage() {
  return <Container maxWidth="xl" sx={{py:5}}>
    <Stack direction={{xs:'column',md:'row'}} justifyContent="space-between" gap={2} mb={4}><Box><Typography variant="h3">Simple, anonymous computation.</Typography><Typography color="text.secondary">No registration, account or cloud history is required.</Typography></Box><Button component={RouterLink} to="/analyze" variant="contained" startIcon={<CloudUploadOutlined/>}>New computation</Button></Stack>
    <Grid container spacing={3}>
      <Grid size={{xs:12,sm:6,lg:3}}><Stat title="Supported forms" value="4" icon={<AssessmentOutlined fontSize="large"/>}/></Grid>
      <Grid size={{xs:12,sm:6,lg:3}}><Stat title="Maximum JSON" value="10 MB" icon={<DescriptionOutlined fontSize="large"/>}/></Grid>
      <Grid size={{xs:12,sm:6,lg:3}}><Stat title="Server retention" value="None" icon={<ShieldOutlined fontSize="large"/>}/></Grid>
      <Grid size={{xs:12,sm:6,lg:3}}><Stat title="Typical workflow" value="3 steps" icon={<SpeedOutlined fontSize="large"/>}/></Grid>
    </Grid>
    <Card sx={{mt:4}}><CardContent sx={{p:4}}><Typography variant="h5" mb={3}>How it works</Typography><Grid container spacing={3}>{[['1','Choose JSON','Select an ITR JSON using the secure system file picker.'],['2','Review preview','Check the detected form, assessment year, masked PAN and validation messages.'],['3','Generate PDF','Download the professional computation report directly to your device.']].map(([number,title,text])=><Grid key={number} size={{xs:12,md:4}}><Stack spacing={1}><Chip label={number} color="secondary" sx={{alignSelf:'flex-start'}}/><Typography variant="h6">{title}</Typography><Typography color="text.secondary">{text}</Typography></Stack></Grid>)}</Grid></CardContent></Card>
  </Container>
}

export function AnalyzePage() {
  const [file,setFile]=useState<File>()
  const [inspection,setInspection]=useState<ReturnInspection>()
  const inspect=useMutation({mutationFn:inspectFile,onSuccess:setInspection})
  const generate=useMutation({mutationFn:()=>generatePdf(file!),onSuccess:response=>{const url=URL.createObjectURL(response.data);const anchor=document.createElement('a');anchor.href=url;anchor.download=`${inspection?.form_name.toLowerCase().replace('-','')}_computation_${inspection?.assessment_year}.pdf`;anchor.click();URL.revokeObjectURL(url)}})
  const choose=(next?:File)=>{setFile(next);setInspection(undefined);if(next) inspect.mutate(next)}
  return <Container maxWidth="lg" sx={{py:5}}><Typography variant="h3">New computation</Typography><Typography color="text.secondary" mb={4}>No account is required. Inspect the masked preview before generating.</Typography><Grid container spacing={3}>
    <Grid size={{xs:12,md:5}}><Card><CardContent sx={{p:4}}><Box component="label" sx={{display:'grid',placeItems:'center',textAlign:'center',p:5,border:'2px dashed',borderColor:'divider',borderRadius:3,cursor:'pointer',bgcolor:'action.hover'}}><CloudUploadOutlined color="secondary" sx={{fontSize:50}}/><Typography variant="h6" mt={2}>{file?.name||'Drop or choose an ITR JSON'}</Typography><Typography variant="body2" color="text.secondary">ITR-1, ITR-2, ITR-3 or ITR-4 • maximum 10 MB</Typography><input hidden type="file" accept="application/json,.json" onChange={event=>choose(event.target.files?.[0])}/></Box>{inspect.isPending&&<LinearProgress sx={{mt:2}}/>}{inspect.isError&&<Alert severity="error" sx={{mt:2}}>{String((inspect.error as any)?.response?.data?.detail||inspect.error)}</Alert>}<TextField select fullWidth label="PDF theme" value="professional" sx={{mt:3}}><MenuItem value="professional">Professional</MenuItem></TextField><Button fullWidth variant="contained" size="large" disabled={!file||!inspection||generate.isPending} onClick={()=>generate.mutate()} startIcon={generate.isPending?<CircularProgress size={18}/>:<DownloadOutlined/>}>{generate.isPending?'Generating…':'Generate PDF'}</Button><Box mt={2}><PrivacyChip/></Box></CardContent></Card></Grid>
    <Grid size={{xs:12,md:7}}>{inspection?<Stack spacing={3}><Card><CardContent sx={{p:4}}><Stack direction="row" justifyContent="space-between" alignItems="start"><Box><Typography variant="overline" color="secondary.main" fontWeight={800}>Detected return</Typography><Typography variant="h4">{inspection.taxpayer_name}</Typography><Typography color="text.secondary">{inspection.form_name} • AY {inspection.assessment_year} • {inspection.masked_pan}</Typography></Box><Chip color={inspection.valid?'success':'warning'} label={inspection.valid?'Ready':'Review'}/></Stack><Stack direction="row" flexWrap="wrap" gap={1} mt={3}>{[inspection.status,inspection.residential_status,inspection.tax_regime].map(value=><Chip key={value} label={value} variant="outlined"/>)}</Stack></CardContent></Card><Grid container spacing={2}><Grid size={{xs:6}}><Stat title="Gross total income" value={money(inspection.gross_total_income)} icon={<TrendingUpOutlined/>}/></Grid><Grid size={{xs:6}}><Stat title="Total income" value={money(inspection.total_income)} icon={<AssessmentOutlined/>}/></Grid><Grid size={{xs:6}}><Stat title="Tax liability" value={money(inspection.total_tax_liability)} icon={<DescriptionOutlined/>}/></Grid><Grid size={{xs:6}}><Stat title={Number(inspection.refund_due)>0?'Refund due':'Tax payable'} value={money(Number(inspection.refund_due)>0?inspection.refund_due:inspection.tax_payable)} icon={<DownloadOutlined/>}/></Grid></Grid>{inspection.errors.map(value=><Alert key={value} severity="error">{value}</Alert>)}{inspection.warnings.map(value=><Alert key={value} severity="warning">{value}</Alert>)}<Card><CardContent><Typography fontWeight={800}>Populated schedules ({inspection.schedules.length})</Typography><Stack direction="row" gap={1} flexWrap="wrap" mt={2}>{inspection.schedules.map(schedule=><Chip key={schedule} size="small" label={schedule}/>)}</Stack></CardContent></Card></Stack>:<Card sx={{height:'100%',minHeight:420,display:'grid',placeItems:'center'}}><Stack alignItems="center" textAlign="center" p={5}><DescriptionOutlined sx={{fontSize:64,color:'text.disabled'}}/><Typography variant="h5" mt={2}>Return preview appears here</Typography><Typography color="text.secondary">Choose a JSON to validate form details and schedules before generating.</Typography></Stack></Card>}</Grid>
  </Grid></Container>
}

export function NotFoundPage(){return <Container sx={{py:10,textAlign:'center'}}><Typography variant="h2">Page not found</Typography><Button component={RouterLink} to="/" sx={{mt:2}}>Return home</Button></Container>}
