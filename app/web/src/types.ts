export type ReturnInspection = {
  form_name: string
  assessment_year: string
  taxpayer_name: string
  masked_pan: string
  status: string
  residential_status: string
  tax_regime: string
  valid: boolean
  schema_validated: boolean
  errors: string[]
  warnings: string[]
  schedules: string[]
  gross_total_income: string
  total_income: string
  total_tax_liability: string
  refund_due: string
  tax_payable: string
}

export type HistoryItem = {
  id: string
  display_name: string
  form_name: string
  assessment_year: string
  taxpayer_name: string
  masked_pan: string
  pdf_size: number
  favorite: boolean
  created_at: string
  download_available: boolean
}

export type TokenPair = { access_token: string; refresh_token: string; token_type: string }
