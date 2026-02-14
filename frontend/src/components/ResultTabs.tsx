import { useState } from 'react'
import type { BuildResult } from '../types'
import BomTab from './BomTab'
import WiringTab from './WiringTab'
import FirmwareTab from './FirmwareTab'
import BuildTab from './BuildTab'
import PreviewTab from './PreviewTab'

interface ResultTabsProps {
  result: BuildResult
}

const tabs = [
  { id: 'preview', label: '3D Preview' },
  { id: 'bom', label: 'Bill of Materials' },
  { id: 'wiring', label: 'Wiring' },
  { id: 'firmware', label: 'Firmware' },
  { id: 'build', label: 'Assembly' },
] as const

type TabId = typeof tabs[number]['id']

export default function ResultTabs({ result }: ResultTabsProps) {
  const [activeTab, setActiveTab] = useState<TabId>('bom')

  return (
    <div className="mt-6">
      <div className="flex border-b border-gray-700">
        {tabs.map(tab => (
          <button
            key={tab.id}
            onClick={() => setActiveTab(tab.id)}
            className={`px-4 py-2 text-sm font-medium transition-colors ${
              activeTab === tab.id
                ? 'border-b-2 border-blue-500 text-blue-400'
                : 'text-gray-500 hover:text-gray-300'
            }`}
          >
            {tab.label}
          </button>
        ))}
      </div>
      <div className="mt-4">
        {activeTab === 'preview' && <PreviewTab enclosure={result.enclosure} projectId={result.project_id} />}
        {activeTab === 'bom' && <BomTab bom={result.bom} />}
        {activeTab === 'wiring' && <WiringTab wiring={result.wiring} />}
        {activeTab === 'firmware' && <FirmwareTab firmware={result.firmware} />}
        {activeTab === 'build' && <BuildTab assembly={result.assembly} />}
      </div>
    </div>
  )
}
