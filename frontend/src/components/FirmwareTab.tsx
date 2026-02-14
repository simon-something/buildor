import { useState } from 'react'
import type { FirmwareProject } from '../types'

interface FirmwareTabProps {
  firmware?: FirmwareProject
}

export default function FirmwareTab({ firmware }: FirmwareTabProps) {
  const [selectedFile, setSelectedFile] = useState(0)

  if (!firmware) return <p className="text-gray-500">Waiting for firmware generation...</p>

  const currentFile = firmware.files[selectedFile]

  return (
    <div className="flex gap-4">
      <div className="w-48 shrink-0">
        <h3 className="mb-2 text-sm font-medium text-gray-400">Files</h3>
        <ul className="space-y-1">
          {firmware.files.map((file, i) => (
            <li key={i}>
              <button
                onClick={() => setSelectedFile(i)}
                className={`w-full rounded px-2 py-1 text-left text-xs font-mono ${
                  i === selectedFile ? 'bg-gray-700 text-blue-400' : 'text-gray-400 hover:text-gray-200'
                }`}
              >
                {file.path}
              </button>
            </li>
          ))}
        </ul>
        <div className="mt-4">
          <p className="text-xs text-gray-500">Platform: {firmware.platform}</p>
          {firmware.dependencies.length > 0 && (
            <div className="mt-2">
              <p className="text-xs text-gray-500">Dependencies:</p>
              <ul className="mt-1 space-y-0.5">
                {firmware.dependencies.map((dep, i) => (
                  <li key={i} className="text-xs text-gray-400">{dep.name} {dep.version}</li>
                ))}
              </ul>
            </div>
          )}
        </div>
      </div>
      <div className="min-w-0 flex-1">
        <div className="rounded-lg border border-gray-700 bg-gray-900 p-4">
          <div className="flex items-center justify-between border-b border-gray-700 pb-2 mb-3">
            <span className="font-mono text-xs text-gray-400">{currentFile?.path}</span>
          </div>
          <pre className="overflow-x-auto text-xs text-gray-300">
            <code>{currentFile?.content}</code>
          </pre>
        </div>
        {firmware.build_instructions && (
          <div className="mt-3 rounded-lg border border-gray-700 bg-gray-900 p-3">
            <h4 className="text-xs font-medium text-gray-400 mb-1">Build Instructions</h4>
            <p className="text-xs text-gray-300 whitespace-pre-wrap">{firmware.build_instructions}</p>
          </div>
        )}
      </div>
    </div>
  )
}
