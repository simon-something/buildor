const API_BASE = '/api'

export async function startBuild(prompt: string): Promise<EventSource> {
  const response = await fetch(`${API_BASE}/build`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ prompt }),
  })
  if (!response.ok) throw new Error(`Build failed: ${response.statusText}`)
  // Return the project_id for SSE connection
  const { project_id } = await response.json()
  return new EventSource(`${API_BASE}/build/${project_id}/stream`)
}

export async function downloadProject(projectId: string): Promise<void> {
  const response = await fetch(`${API_BASE}/projects/${projectId}/download`)
  if (!response.ok) throw new Error('Download failed')
  const blob = await response.blob()
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = `buildor-project-${projectId}.zip`
  a.click()
  URL.revokeObjectURL(url)
}
