import { useState } from 'react'

interface PromptInputProps {
  onSubmit: (prompt: string) => void
  isBuilding: boolean
}

export default function PromptInput({ onSubmit, isBuilding }: PromptInputProps) {
  const [prompt, setPrompt] = useState('')

  const handleSubmit = () => {
    if (prompt.trim() && !isBuilding) {
      onSubmit(prompt.trim())
    }
  }

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' && (e.metaKey || e.ctrlKey)) {
      handleSubmit()
    }
  }

  return (
    <div className="rounded-lg border border-gray-700 bg-gray-900 p-4">
      <textarea
        value={prompt}
        onChange={(e) => setPrompt(e.target.value)}
        onKeyDown={handleKeyDown}
        placeholder="Describe what you want to build... e.g., 'A portable CO2 monitor with a display and buzzer alert'"
        className="w-full resize-none rounded-md border-none bg-transparent text-gray-100 placeholder-gray-500 outline-none"
        rows={3}
        disabled={isBuilding}
      />
      <div className="mt-3 flex items-center justify-between">
        <span className="text-xs text-gray-500">Cmd+Enter to submit</span>
        <button
          onClick={handleSubmit}
          disabled={!prompt.trim() || isBuilding}
          className="rounded-md bg-blue-600 px-4 py-2 text-sm font-medium text-white transition-colors hover:bg-blue-500 disabled:cursor-not-allowed disabled:opacity-50"
        >
          {isBuilding ? 'Building...' : 'Build →'}
        </button>
      </div>
    </div>
  )
}
