import type { AnalysisResponse } from './types'

export async function analyzeLeaf(file: File, lat?: number, lon?: number): Promise<AnalysisResponse> {
  const formData = new FormData()
  formData.append('image', file)
  if (lat !== undefined && !Number.isNaN(lat)) formData.append('lat', String(lat))
  if (lon !== undefined && !Number.isNaN(lon)) formData.append('lon', String(lon))

  const response = await fetch('/api/analyze', {
    method: 'POST',
    body: formData,
  })

  if (!response.ok) {
    const errorBody = await response.json().catch(() => ({ detail: 'Request failed' }))
    throw new Error(errorBody.detail ?? 'Request failed')
  }
  return response.json()
}
