import type { AgentEvent } from '../hooks/useAgentCall'

interface Props {
    events: AgentEvent[]
}

function getGaugeColor(score: number): string {
    if (score <= 3) return '#00e676'        // green — calm
    if (score <= 6) return '#ffa726'        // amber — mild stress
    return '#ff1744'                        // red — high stress
}

export default function StressGauge({ events }: Props) {
    const latest = events.findLast(e => e.type === 'body_language_update')

    const score = latest?.stress_score ?? 0
    const posture = latest?.posture_class ?? 'neutral'
    const signals: string[] = latest?.signals ?? []
    const interpretation = latest?.text ?? ''

    const R = 56
    const CIRCUMFERENCE = 2 * Math.PI * R
    const pct = score / 10
    const offset = CIRCUMFERENCE * (1 - pct)
    const color = getGaugeColor(score)

    return (
        <div className="glass stress-gauge-panel">
            <div className="gauge-title">
                🧠 Stress &amp; Posture Gauge
            </div>

            {/* Circular gauge */}
            <div className="gauge-ring-wrap">
                <svg width="140" height="140" viewBox="0 0 140 140">
                    <circle
                        className="gauge-ring-bg"
                        cx="70" cy="70" r={R}
                        strokeWidth="10" fill="none"
                    />
                    <circle
                        className="gauge-ring-fill"
                        cx="70" cy="70" r={R}
                        strokeWidth="10" fill="none"
                        stroke={color}
                        strokeDasharray={CIRCUMFERENCE}
                        strokeDashoffset={offset}
                    />
                </svg>
                <div className="gauge-center">
                    <div className="gauge-score" style={{ color }}>{score.toFixed(1)}</div>
                    <div className="gauge-label">/ 10</div>
                </div>
            </div>

            {/* Posture classification */}
            <div className={`posture-badge ${posture}`}>{posture} posture</div>

            {/* Signal chips */}
            {signals.length > 0 && (
                <div className="signal-chips">
                    {signals.map(s => (
                        <span key={s} className="signal-chip">{s}</span>
                    ))}
                </div>
            )}

            {/* Gemini interpretation */}
            {interpretation ? (
                <div className="gauge-interpretation">"{interpretation}"</div>
            ) : (
                <div className="gauge-interpretation" style={{ opacity: 0.4 }}>
                    Analyzing posture...
                </div>
            )}
        </div>
    )
}
