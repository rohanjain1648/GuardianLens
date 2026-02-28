import { useEffect, useRef } from 'react'
import type { AgentMode } from './ModeSelector'
import type { AgentEvent } from '../hooks/useAgentCall'

interface Props {
    mode: AgentMode
    events: AgentEvent[]
    isSpeaking: boolean
}

const MODE_ICON: Record<AgentMode, string> = {
    coach: '🏋️',
    sentinel: '🔒',
    companion: '👁️',
    body_language: '🧠',
}

export default function TranscriptPanel({ mode, events, isSpeaking }: Props) {
    const bottomRef = useRef<HTMLDivElement>(null)

    // Auto-scroll to latest
    useEffect(() => {
        bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
    }, [events.length])

    const transcripts = events.filter(
        e => e.type === 'ai_transcript' || e.type === 'body_language_update'
    )

    return (
        <div className="glass transcript-panel">
            <div className="transcript-header">
                <span>{MODE_ICON[mode]}</span>
                <span>AI Insights</span>
                {isSpeaking && (
                    <div className="waveform" style={{ color: 'currentColor', marginLeft: 'auto' }}>
                        {[1, 2, 3, 4, 5].map(i => <div key={i} className="wave-bar" />)}
                    </div>
                )}
            </div>

            {transcripts.length === 0 ? (
                <div className="transcript-empty">
                    <div style={{ fontSize: '1.6rem', marginBottom: 8 }}>👂</div>
                    <div>Waiting for AI insights...</div>
                    <div style={{ fontSize: '0.75rem', marginTop: 4, opacity: 0.5 }}>The agent is analyzing the video feed</div>
                </div>
            ) : (
                transcripts.map((evt, i) => (
                    <div key={i} className={`transcript-msg ${mode}`}>
                        <div style={{ opacity: 0.45, fontSize: '0.7rem', marginBottom: 4, fontFamily: 'monospace' }}>
                            {new Date(evt.timestamp).toLocaleTimeString()}
                        </div>
                        {evt.text}
                    </div>
                ))
            )}
            <div ref={bottomRef} />
        </div>
    )
}
