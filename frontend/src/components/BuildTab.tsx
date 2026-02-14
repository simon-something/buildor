import type { AssemblyGuide } from '../types'

interface BuildTabProps {
  assembly?: AssemblyGuide
}

const difficultyColors = {
  beginner: 'bg-green-900 text-green-300',
  intermediate: 'bg-yellow-900 text-yellow-300',
  advanced: 'bg-red-900 text-red-300',
}

export default function BuildTab({ assembly }: BuildTabProps) {
  if (!assembly) return <p className="text-gray-500">Waiting for assembly guide...</p>

  return (
    <div>
      <div className="mb-4 flex items-center gap-4">
        <span className={`rounded-full px-3 py-1 text-xs font-medium ${difficultyColors[assembly.difficulty]}`}>
          {assembly.difficulty}
        </span>
        <span className="text-sm text-gray-400">~{assembly.estimated_time_minutes} min</span>
        {assembly.tools_needed.length > 0 && (
          <span className="text-sm text-gray-500">Tools: {assembly.tools_needed.join(', ')}</span>
        )}
      </div>
      <div className="space-y-4">
        {assembly.steps.map((step) => (
          <div key={step.order} className="rounded-lg border border-gray-700 bg-gray-900 p-4">
            <div className="flex items-start gap-3">
              <span className="flex h-7 w-7 shrink-0 items-center justify-center rounded-full bg-blue-900 text-sm font-bold text-blue-300">
                {step.order}
              </span>
              <div>
                <h3 className="font-medium text-gray-200">{step.title}</h3>
                <p className="mt-1 text-sm text-gray-400">{step.description}</p>
                {step.parts_needed.length > 0 && (
                  <div className="mt-2 flex flex-wrap gap-1">
                    {step.parts_needed.map((part, i) => (
                      <span key={i} className="rounded bg-gray-800 px-2 py-0.5 text-xs text-gray-400">{part}</span>
                    ))}
                  </div>
                )}
                {step.tip && <p className="mt-2 text-xs text-yellow-400/80">💡 {step.tip}</p>}
              </div>
            </div>
          </div>
        ))}
      </div>
    </div>
  )
}
