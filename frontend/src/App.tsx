import { useState } from 'react'
import ModeSelector, { type AgentMode } from './components/ModeSelector'
import VideoCall from './components/VideoCall'
import TranscriptPanel from './components/TranscriptPanel'
import StressGauge from './components/StressGauge'
import AlertBanner from './components/AlertBanner'
import { useAgentCall } from './hooks/useAgentCall'

const MODE_DISPLAY: Record<AgentMode, { label: string; color: string }> = {
    coach: { label: '🏋️ Sport Coach', color: '#00e676' },
    sentinel: { label: '🔒 Smart Sentinel', color: '#ff1744' },
    companion: { label: '👁️ Accessibility Companion', color: '#2979ff' },
    body_language: { label: '🧠 Body Language Translator', color: '#d500f9' },
}

export default function App() {
    const [mode, setMode] = useState<AgentMode | null>(null)
    const { isJoining, events, isSpeaking, error, joinCall, leaveCall } = useAgentCall()

    const handleModeSelect = async (m: AgentMode) => {
        setMode(m)
        await joinCall(m)
    }

    const handleLeave = async () => {
        await leaveCall()
        setMode(null)
    }

    const { label: modeLabel, color: modeColor } = mode ? MODE_DISPLAY[mode] : { label: '', color: '#fff' }

    return (
        <div className="app">
            {/* Header */}
            <header className="header">
                <div className="header-logo">Guardian<span>Lens</span></div>
                <div className="header-badge">Vision AI</div>
                <div className="header-spacer" />
                {mode && (
                    <div className="header-mode-pill">
                        <span className="dot" style={{ background: modeColor }} />
                        <span style={{ color: modeColor }}>{modeLabel}</span>
                    </div>
                )}
            </header>

            {/* Alert overlay (Sentinel only) */}
            {mode === 'sentinel' && <AlertBanner events={events} />}

            {/* Main content */}
            {!mode ? (
                <ModeSelector onSelect={handleModeSelect} />
            ) : isJoining ? (
                <div className="loading-spinner" style={{ marginTop: '15vh' }}>
                    <div className="spinner-ring" style={{ borderTopColor: modeColor }} />
                    <div style={{ color: modeColor }}>Launching {modeLabel}...</div>
                    <div style={{ fontSize: '0.78rem', opacity: 0.5 }}>Connecting to Stream edge network</div>
                </div>
            ) : error ? (
                <div className="loading-spinner" style={{ marginTop: '15vh' }}>
                    <div style={{ fontSize: '2rem' }}>⚠️</div>
                    <div style={{ color: '#ff1744' }}>Connection failed</div>
                    <div style={{ fontSize: '0.8rem', opacity: 0.6, maxWidth: 320, textAlign: 'center' }}>{error}</div>
                    <button
                        className="btn-leave"
                        style={{ marginTop: 16 }}
                        onClick={handleLeave}
                    >
                        Back to Mode Select
                    </button>
                </div>
            ) : (
                <div className="session-page">
                    {/* Left: live video */}
                    <VideoCall
                        mode={mode}
                        onLeave={handleLeave}
                        events={events}
                        isSpeaking={isSpeaking}
                    />

                    {/* Right: insights panel */}
                    <div className="right-panel">
                        {mode === 'body_language' && <StressGauge events={events} />}
                        <TranscriptPanel mode={mode} events={events} isSpeaking={isSpeaking} />

                        {mode === 'sentinel' && (() => {
                            const latest = events.filter(e => e.type === 'sentinel_status' || e.type === 'security_alert').at(-1)
                            const score = latest?.threat_score ?? 0
                            const barColor = score >= 7 ? '#ff1744' : score >= 4 ? '#ffa726' : '#00e676'
                            return (
                                <div className="glass sentinel-status">
                                    <span style={{ fontSize: '0.75rem', color: 'rgba(255,255,255,0.5)' }}>Threat Level</span>
                                    <div className="threat-bar-track">
                                        <div
                                            className="threat-bar-fill"
                                            style={{ width: `${score * 10}%`, background: barColor }}
                                        />
                                    </div>
                                    <span style={{ fontFamily: 'monospace', fontSize: '0.8rem', color: barColor }}>
                                        {score.toFixed(1)}/10
                                    </span>
                                </div>
                            )
                        })()}
                    </div>

                    {/* Session info footer */}
                    <div className="session-info">
                        <span>📡 Stream Edge Network</span>
                        <span style={{ opacity: 0.3 }}>·</span>
                        <span><strong>Mode:</strong> {modeLabel}</span>
                        <span style={{ opacity: 0.3 }}>·</span>
                        <span><strong>Events:</strong> {events.length}</span>
                        <span style={{ marginLeft: 'auto', fontSize: '0.72rem', opacity: 0.4 }}>
                            GuardianLens v1.0 — Vision Possible Hackathon
                        </span>
                    </div>
                </div>
            )}
        </div>
    )
}
