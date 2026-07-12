export const legal = {
  publisher: import.meta.env.VITE_PUBLISHER_NAME || 'Yuvraj Singh',
  privacyEmail: import.meta.env.VITE_PRIVACY_EMAIL || 'singhyuvr.aj1211.ys@gmail.com',
  supportEmail: import.meta.env.VITE_SUPPORT_EMAIL || 'singhyuvr.aj1211.ys@gmail.com',
  country: import.meta.env.VITE_PUBLISHER_COUNTRY || 'India',
  website: import.meta.env.VITE_WEBSITE_URL || 'https://itr-computation.vercel.app',
  hostingRegion: import.meta.env.VITE_HOSTING_REGION || 'Oregon, United States (Render US West), with the website delivered through Vercel',
  databaseProvider: import.meta.env.VITE_DATABASE_PROVIDER || 'Not configured',
  objectStorageProvider: import.meta.env.VITE_OBJECT_STORAGE_PROVIDER || 'Not configured',
  effectiveDate: import.meta.env.VITE_POLICY_EFFECTIVE_DATE || '13 July 2026',
}

export const legalConfigured = ![
  legal.publisher,
  legal.privacyEmail,
  legal.supportEmail,
  legal.hostingRegion,
].some(value => !value || value.includes('required') || value.includes('must be confirmed'))

export const cloudHistoryConfigured =
  legal.databaseProvider !== 'Not configured' && legal.objectStorageProvider !== 'Not configured'
