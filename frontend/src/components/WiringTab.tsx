import type { WiringDiagram } from '../types'

interface WiringTabProps {
  wiring?: WiringDiagram
}

export default function WiringTab({ wiring }: WiringTabProps) {
  if (!wiring) return <p className="text-gray-500">Waiting for wiring diagram...</p>

  return (
    <div className="space-y-6">
      {wiring.svg_content && (
        <div className="overflow-hidden rounded-lg border border-gray-700">
          <div dangerouslySetInnerHTML={{ __html: wiring.svg_content }} />
        </div>
      )}

      {wiring.pin_assignments.length > 0 && (
        <div>
          <h3 className="mb-2 text-sm font-medium text-gray-300">Pin Assignments</h3>
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b border-gray-700 text-left text-gray-400">
                <th className="pb-2 pr-4">Board Pin</th>
                <th className="pb-2 pr-4">Connected To</th>
                <th className="pb-2">Function</th>
              </tr>
            </thead>
            <tbody>
              {wiring.pin_assignments.map((pa, i) => (
                <tr key={i} className="border-b border-gray-800">
                  <td className="py-2 pr-4 font-mono text-blue-400">{pa.board_pin}</td>
                  <td className="py-2 pr-4 text-gray-300">{pa.connected_to}</td>
                  <td className="py-2 text-gray-400">{pa.function}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  )
}
