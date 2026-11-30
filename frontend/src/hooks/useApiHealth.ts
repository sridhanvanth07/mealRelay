import { useEffect, useState } from 'react'
import { getHealth } from '../services/health'

export type ApiHealthState = 'checking' | 'connected' | 'unavailable'

export function useApiHealth(): ApiHealthState {
  const [state, setState] = useState<ApiHealthState>('checking')

  useEffect(() => {
    const controller = new AbortController()
    getHealth(controller.signal)
      .then(() => setState('connected'))
      .catch(() => {
        if (!controller.signal.aborted) setState('unavailable')
      })
    return () => controller.abort()
  }, [])

  return state
}
