import { useState } from 'react'

interface RefineInputProps {
  onSubmit: (prompt: string) => void
  isBuilding: boolean
}

export default function RefineInput({ onSubmit, isBuilding }: RefineInputProps) {
  const [prompt, setPrompt] = useState('')

  const handleSubmit = () => {
    if (prompt.trim() && !isBuilding) {
      onSubmit(prompt.trim())
      setPrompt('')
    }
  }

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' && (e.metaKey || e.ctrlKey)) {
      handleSubmit()
    }
  }

  return (
    <div className="mt-6 rounded-lg border border-gray-700 bg-gray-900 p-4">
      <label className="mb-2 block text-sm font-medium text-gray-400">
        Refine your project
      </label>
      <textarea
        value={prompt}
        onChange={(e) => setPrompt(e.target.value)}
        onKeyDown={handleKeyDown}
        placeholder="Describe what to change... e.g., 'Use a larger TFT display instead of OLED' or 'Add Bluetooth connectivity'"
        className="w-full resize-none rounded-md border-none bg-transparent text-sm text-gray-100 placeholder-gray-500 outline-none"
        rows={2}
        disabled={isBuilding}
      />
      <div className="mt-2 flex items-center justify-between">
        <span className="text-xs text-gray-500">Cmd+Enter to submit</span>
        <button
          onClick={handleSubmit}
          disabled={!prompt.trim() || isBuilding}
          className="rounded-md bg-purple-600 px-4 py-1.5 text-sm font-medium text-white transition-colors hover:bg-purple-500 disabled:cursor-not-allowed disabled:opacity-50"
        >
          {isBuilding ? 'Refining...' : 'Refine'}
        </button>
      </div>
    </div>
  )
}
