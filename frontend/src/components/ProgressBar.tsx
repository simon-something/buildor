import type { StageState } from '../hooks/useBuild'

interface ProgressBarProps {
  stages: StageState[]
  isVisible: boolean
}

const statusIcons: Record<string, string> = {
  pending: '○',
  running: '◉',
  completed: '✓',
  error: '✗',
}

const statusColors: Record<string, string> = {
  pending: 'text-gray-500',
  running: 'text-blue-400 animate-pulse',
  completed: 'text-green-400',
  error: 'text-red-400',
}

export default function ProgressBar({ stages, isVisible }: ProgressBarProps) {
  if (!isVisible) return null

  return (
    <div className="mt-4 rounded-lg border border-gray-700 bg-gray-900 p-4">
      <div className="space-y-2">
        {stages.map((stage) => (
          <div key={stage.stage} className="flex items-center gap-3">
            <span className={`text-sm font-mono ${statusColors[stage.status]}`}>
              {statusIcons[stage.status]}
            </span>
            <span className={`text-sm ${stage.status === 'pending' ? 'text-gray-500' : 'text-gray-300'}`}>
              {stage.label}
            </span>
          </div>
        ))}
      </div>
    </div>
  )
}
