import { Suspense } from 'react'
import type { EnclosureDesign } from '../types'

interface PreviewTabProps {
  enclosure?: EnclosureDesign
  projectId?: string
}

export default function PreviewTab({ enclosure, projectId }: PreviewTabProps) {
  if (!enclosure) return <p className="text-gray-500">Waiting for enclosure generation...</p>

  return (
    <div>
      <div className="mb-4 flex items-center gap-4">
        {enclosure.dimensions_mm.length === 3 && (
          <span className="text-sm text-gray-400">
            {enclosure.dimensions_mm[0]} × {enclosure.dimensions_mm[1]} × {enclosure.dimensions_mm[2]} mm
          </span>
        )}
        {enclosure.features.length > 0 && (
          <div className="flex gap-1">
            {enclosure.features.map((f, i) => (
              <span key={i} className="rounded bg-gray-800 px-2 py-0.5 text-xs text-gray-400">{f}</span>
            ))}
          </div>
        )}
      </div>

      <div className="h-96 rounded-lg border border-gray-700 bg-gray-900 flex items-center justify-center">
        <Suspense fallback={<p className="text-gray-500">Loading 3D viewer...</p>}>
          {enclosure.gltf_path ? (
            <p className="text-gray-400">3D Preview: {enclosure.gltf_path}</p>
          ) : (
            <p className="text-gray-500">No 3D model available yet</p>
          )}
        </Suspense>
      </div>

      <div className="mt-4 flex gap-2">
        {enclosure.stl_path && (
          <a href={`/api/projects/${projectId}/files/${enclosure.stl_path}`} download className="rounded bg-gray-700 px-3 py-1.5 text-sm text-gray-300 hover:bg-gray-600">
            Download STL
          </a>
        )}
        {enclosure.step_path && (
          <a href={`/api/projects/${projectId}/files/${enclosure.step_path}`} download className="rounded bg-gray-700 px-3 py-1.5 text-sm text-gray-300 hover:bg-gray-600">
            Download STEP
          </a>
        )}
      </div>
    </div>
  )
}
