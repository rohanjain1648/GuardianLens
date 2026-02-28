import { useState } from 'react'

export type AgentMode = 'coach' | 'sentinel' | 'companion' | 'body_language'

const MODES = [
    {
        id: 'coach' as AgentMode,
        icon: '🏋️',
        label: 'Sport Coach',
        desc: 'Real-time rep counting, form scoring, and AI voice coaching. Like having a personal trainer in the room.',
        tags: ['YOLO Pose', 'Gemini Flash', 'Rep Counter'],
        cta: 'Start Training',
    },
    {
        id: 'sentinel' as AgentMode,
        icon: '🔒',
        label: 'Smart Sentinel',
        desc: 'AI-powered security camera with threat zone detection and instant natural-language alerts.',
        tags: ['YOLOv8', 'Threat Scoring', 'Live Alerts'],
        cta: 'Activate Guard',
    },
    {
        id: 'companion' as AgentMode,
        icon: '👁️',
        label: 'Accessibility Companion',
        desc: 'A warm second pair of eyes — Moondream captions the scene, Gemini narrates it in real time.',
        tags: ['Moondream VLM', 'Gemini Flash', 'TTS'],
        cta: 'Enable Narration',
    },
    {
        id: 'body_language' as AgentMode,
        icon: '🧠',
        label: 'Body Language Translator',
        desc: 'Detect hidden stress, resistance, and emotional cues from posture and gesture in real time.',
        tags: ['YOLO Pose', 'Stress Signals', 'Gemini Psychologist'],
        cta: 'Read Body Language',
    },
]

interface Props {
    onSelect: (mode: AgentMode) => void
}

export default function ModeSelector({ onSelect }: Props) {
    const [launching, setLaunching] = useState<AgentMode | null>(null)

    const handleSelect = async (mode: AgentMode) => {
        setLaunching(mode)
        await new Promise(r => setTimeout(r, 300))
        onSelect(mode)
    }

    return (
        <div className="mode-selector-page">
            <div className="mode-selector-heading">
                <h1>Choose Your Vision<br /><em style={{ fontStyle: 'normal', opacity: 0.6 }}>AI Agent</em></h1>
                <p>Deploy a real-time multi-modal agent that watches, listens, and understands — powered by Stream's edge network and the world's best AI models.</p>
            </div>
            <div className="mode-grid">
                {MODES.map(m => (
                    <div
                        key={m.id}
                        className="mode-card"
                        data-mode={m.id}
                        onClick={() => handleSelect(m.id)}
                    >
                        <div className="mode-icon">{m.icon}</div>
                        <div className="mode-label">{m.label}</div>
                        <div className="mode-desc">{m.desc}</div>
                        <div className="mode-tags">
                            {m.tags.map(t => <span key={t} className="mode-tag">{t}</span>)}
                        </div>
                        <button
                            className="mode-cta"
                            disabled={launching === m.id}
                            onClick={e => { e.stopPropagation(); handleSelect(m.id) }}
                        >
                            {launching === m.id ? '⏳ Launching...' : `${m.icon} ${m.cta}`}
                        </button>
                    </div>
                ))}
            </div>
        </div>
    )
}
