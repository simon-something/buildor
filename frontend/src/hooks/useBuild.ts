import { useState, useCallback } from 'react'
import type { PipelineStage, StageStatus, StageProgress, BuildResult } from '../types'

const STAGES: PipelineStage[] = [
  'interpreter', 'parts_selector', 'validator', 'cad_generator',
  'wiring_generator', 'firmware_generator', 'assembly_generator',
]

const STAGE_LABELS: Record<PipelineStage, string> = {
  interpreter: 'Interpreting prompt',
  parts_selector: 'Selecting parts',
  validator: 'Validating design',
  cad_generator: 'Generating enclosure',
  wiring_generator: 'Creating wiring diagram',
  firmware_generator: 'Generating firmware',
  assembly_generator: 'Writing assembly guide',
}

export interface StageState {
  stage: PipelineStage
  label: string
  status: StageStatus
}

export function useBuild() {
  const [stages, setStages] = useState<StageState[]>(
    STAGES.map(s => ({ stage: s, label: STAGE_LABELS[s], status: 'pending' as StageStatus }))
  )
  const [result, setResult] = useState<BuildResult | null>(null)
  const [isBuilding, setIsBuilding] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [sseUrl, setSseUrl] = useState<string | null>(null)

  const startBuild = useCallback(async (prompt: string) => {
    setIsBuilding(true)
    setError(null)
    setResult(null)
    setStages(STAGES.map(s => ({ stage: s, label: STAGE_LABELS[s], status: 'pending' })))

    try {
      const response = await fetch('/api/build', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ prompt }),
      })
      if (!response.ok) throw new Error(`Build failed: ${response.statusText}`)
      const { project_id } = await response.json()
      setSseUrl(`/api/build/${project_id}/stream`)
      setResult(prev => ({ ...prev, project_id } as BuildResult))
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Unknown error')
      setIsBuilding(false)
    }
  }, [])

  const handleStageEvent = useCallback((event: StageProgress) => {
    setStages(prev => prev.map(s =>
      s.stage === event.stage ? { ...s, status: event.status } : s
    ))
    if (event.data) {
      setResult(prev => ({ ...prev, [event.stage === 'parts_selector' ? 'bom' : event.stage]: event.data } as BuildResult))
    }
  }, [])

  const startRefine = useCallback(async (refinementPrompt: string) => {
    if (!result?.project_id) return

    setIsBuilding(true)
    setError(null)
    setStages(STAGES.map(s => ({ stage: s, label: STAGE_LABELS[s], status: 'pending' })))

    try {
      const response = await fetch(`/api/projects/${result.project_id}/refine`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ prompt: refinementPrompt }),
      })
      if (!response.ok) throw new Error(`Refine failed: ${response.statusText}`)
      const { project_id } = await response.json()
      setSseUrl(`/api/build/${project_id}/stream`)
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Unknown error')
      setIsBuilding(false)
    }
  }, [result?.project_id])

  const handleComplete = useCallback(() => {
    setIsBuilding(false)
    setSseUrl(null)
  }, [])

  const handleError = useCallback(() => {
    setError('Connection lost')
    setIsBuilding(false)
    setSseUrl(null)
  }, [])

  return {
    stages, result, isBuilding, error, sseUrl,
    startBuild, startRefine, handleStageEvent, handleComplete, handleError,
  }
}
