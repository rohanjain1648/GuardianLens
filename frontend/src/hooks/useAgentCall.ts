import { useState, useCallback, useRef } from 'react'
import type { AgentMode } from '../components/ModeSelector'

export interface AgentEvent {
    type: string
    mode?: string
    text?: string
    timestamp: number
    threat_score?: number
    detected_objects?: string[]
    bounding_boxes?: any[]
    zone_alerts?: string[]
    stress_score?: number
    posture_class?: string
    signals?: string[]
    confidence?: number
    data?: any
    [key: string]: any
}

interface AgentCallState {
    callId: string | null
    isJoining: boolean
    isConnected: boolean
    events: AgentEvent[]
    isSpeaking: boolean
    error: string | null
}

const API_BASE = '/api'

export function useAgentCall() {
    const [state, setState] = useState<AgentCallState>({
        callId: null,
        isJoining: false,
        isConnected: false,
        events: [],
        isSpeaking: false,
        error: null,
    })

    const pollingRef = useRef<ReturnType<typeof setInterval> | null>(null)
    const callIdRef = useRef<string | null>(null)

    const appendEvent = useCallback((event: Omit<AgentEvent, 'timestamp'>) => {
        setState(prev => {
            const newEvents = [...prev.events, { ...event, timestamp: Date.now() }]
            // Limit to last 50 events
            return { ...prev, events: newEvents.slice(-50), isSpeaking: true }
        })
        // Auto-clear speaking state after 3s
        setTimeout(() => setState(prev => ({ ...prev, isSpeaking: false })), 3000)
    }, [])

    // Poll backend for events via SSE or polling endpoint
    const startPolling = useCallback((callId: string, mode: AgentMode) => {
        if (pollingRef.current) clearInterval(pollingRef.current)

        pollingRef.current = setInterval(async () => {
            try {
                const res = await fetch(`${API_BASE}/events/${callId}`)
                if (!res.ok) return
                const data = await res.json()
                if (data.events?.length) {
                    data.events.forEach((evt: any) => appendEvent(evt))
                }
            } catch (_) {
                // Silently ignore polling errors
            }
        }, 1500)
    }, [appendEvent])

    const joinCall = useCallback(async (mode: AgentMode): Promise<string | null> => {
        setState(prev => ({ ...prev, isJoining: true, error: null, events: [] }))

        try {
            const res = await fetch(`${API_BASE}/join`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ mode }),
            })

            if (!res.ok) {
                const err = await res.json()
                throw new Error(err.detail || 'Failed to join')
            }

            const { call_id } = await res.json()
            callIdRef.current = call_id

            setState(prev => ({
                ...prev,
                callId: call_id,
                isJoining: false,
                isConnected: true,
            }))

            startPolling(call_id, mode)
            return call_id
        } catch (err: any) {
            setState(prev => ({
                ...prev,
                isJoining: false,
                error: err.message,
            }))
            return null
        }
    }, [startPolling])

    const leaveCall = useCallback(async () => {
        if (pollingRef.current) {
            clearInterval(pollingRef.current)
            pollingRef.current = null
        }

        const callId = callIdRef.current
        if (callId) {
            try {
                await fetch(`${API_BASE}/leave`, {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ call_id: callId }),
                })
            } catch (_) { }
        }

        callIdRef.current = null
        setState({
            callId: null,
            isJoining: false,
            isConnected: false,
            events: [],
            isSpeaking: false,
            error: null,
        })
    }, [])

    return { ...state, joinCall, leaveCall }
}
