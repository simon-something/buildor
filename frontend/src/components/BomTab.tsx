import type { BOM } from '../types'

interface BomTabProps {
  bom?: BOM
}

export default function BomTab({ bom }: BomTabProps) {
  if (!bom) return <p className="text-gray-500">Waiting for parts selection...</p>

  return (
    <div>
      <div className="overflow-x-auto">
        <table className="w-full text-sm">
          <thead>
            <tr className="border-b border-gray-700 text-left text-gray-400">
              <th className="pb-2 pr-4">Part</th>
              <th className="pb-2 pr-4">MPN</th>
              <th className="pb-2 pr-4">Category</th>
              <th className="pb-2 pr-4 text-right">Qty</th>
              <th className="pb-2 pr-4 text-right">Price</th>
              <th className="pb-2">Supplier</th>
            </tr>
          </thead>
          <tbody>
            {bom.all_entries.map((entry, i) => (
              <tr key={i} className="border-b border-gray-800">
                <td className="py-2 pr-4 text-gray-200">{entry.name}</td>
                <td className="py-2 pr-4 font-mono text-xs text-gray-400">{entry.part_mpn}</td>
                <td className="py-2 pr-4">
                  <span className="rounded bg-gray-800 px-2 py-0.5 text-xs text-gray-400">{entry.category}</span>
                </td>
                <td className="py-2 pr-4 text-right text-gray-300">{entry.quantity}</td>
                <td className="py-2 pr-4 text-right text-gray-300">${(entry.unit_price * entry.quantity).toFixed(2)}</td>
                <td className="py-2">
                  {entry.supplier_url ? (
                    <a href={entry.supplier_url} target="_blank" rel="noopener noreferrer" className="text-blue-400 hover:text-blue-300">
                      Buy →
                    </a>
                  ) : (
                    <span className="text-gray-600">—</span>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
          <tfoot>
            <tr className="border-t border-gray-600">
              <td colSpan={4} className="pt-3 text-right font-medium text-gray-300">Total:</td>
              <td className="pt-3 text-right font-bold text-green-400">${bom.total_cost.toFixed(2)}</td>
              <td></td>
            </tr>
          </tfoot>
        </table>
      </div>
    </div>
  )
}
