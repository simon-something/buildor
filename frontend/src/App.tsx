import { useState } from 'react'
import PromptInput from './components/PromptInput'
import type { BuildResult } from './types'

export default function App() {
  const [isBuilding, setIsBuilding] = useState(false)
  const [result, setResult] = useState<BuildResult | null>(null)

  const handleBuild = (prompt: string) => {
    setIsBuilding(true)
    setResult(null)
    // TODO: Connect to SSE in Task 15
    console.log('Building:', prompt)
    // Temporary: simulate completion after 2s
    setTimeout(() => setIsBuilding(false), 2000)
  }

  return (
    <div className="min-h-screen bg-gray-950 text-gray-100">
      <header className="border-b border-gray-800 px-6 py-4">
        <div className="mx-auto flex max-w-6xl items-center justify-between">
          <h1 className="text-xl font-bold">Buildor</h1>
          <span className="text-sm text-gray-500">Describe hardware, get a buildable prototype</span>
        </div>
      </header>
      <main className="mx-auto max-w-6xl p-6">
        <PromptInput onSubmit={handleBuild} isBuilding={isBuilding} />
        {/* TODO: ProgressBar (Task 15) and ResultTabs (Task 16+) go here */}
      </main>
    </div>
  )
}
