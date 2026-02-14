import PromptInput from './components/PromptInput'
import ProgressBar from './components/ProgressBar'
import ResultTabs from './components/ResultTabs'
import RefineInput from './components/RefineInput'
import { useBuild } from './hooks/useBuild'
import { useSSE } from './hooks/useSSE'

export default function App() {
  const { stages, result, isBuilding, error, sseUrl, startBuild, startRefine, handleStageEvent, handleComplete, handleError } = useBuild()
  useSSE(sseUrl, { onEvent: handleStageEvent, onComplete: handleComplete, onError: handleError })

  const hasResults = result && !isBuilding

  return (
    <div className="min-h-screen bg-gray-950 text-gray-100">
      <header className="border-b border-gray-800 px-6 py-4">
        <div className="mx-auto flex max-w-6xl items-center justify-between">
          <h1 className="text-xl font-bold">Buildor</h1>
          <span className="text-sm text-gray-500">Describe hardware, get a buildable prototype</span>
        </div>
      </header>
      <main className="mx-auto max-w-6xl p-6">
        <PromptInput onSubmit={startBuild} isBuilding={isBuilding} />
        {error && <div className="mt-4 rounded-lg border border-red-800 bg-red-950 p-3 text-sm text-red-300">{error}</div>}
        <ProgressBar stages={stages} isVisible={isBuilding || !!result} />
        {result && <ResultTabs result={result} />}
        {hasResults && <RefineInput onSubmit={startRefine} isBuilding={isBuilding} />}
      </main>
    </div>
  )
}
