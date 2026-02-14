import { useEffect, useRef, useCallback, useState } from 'react'
import type { StageProgress } from '../types'

interface UseSSEOptions {
  onEvent: (event: StageProgress) => void
  onError?: (error: Event) => void
  onComplete?: () => void
}

export function useSSE(url: string | null, options: UseSSEOptions) {
  const eventSourceRef = useRef<EventSource | null>(null)
  const [isConnected, setIsConnected] = useState(false)

  useEffect(() => {
    if (!url) return

    const es = new EventSource(url)
    eventSourceRef.current = es

    es.onopen = () => setIsConnected(true)

    es.addEventListener('stage_update', (event) => {
      const data: StageProgress = JSON.parse(event.data)
      options.onEvent(data)
    })

    es.addEventListener('complete', () => {
      options.onComplete?.()
      es.close()
      setIsConnected(false)
    })

    es.onerror = (error) => {
      options.onError?.(error)
      es.close()
      setIsConnected(false)
    }

    return () => {
      es.close()
      setIsConnected(false)
    }
  }, [url])

  const close = useCallback(() => {
    eventSourceRef.current?.close()
    setIsConnected(false)
  }, [])

  return { isConnected, close }
}
