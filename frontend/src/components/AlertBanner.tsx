import { useEffect, useState } from 'react'
import type { AgentEvent } from '../hooks/useAgentCall'

interface Props {
    events: AgentEvent[]
}

export default function AlertBanner({ events }: Props) {
    const [visibleAlert, setVisibleAlert] = useState<AgentEvent | null>(null)

    useEffect(() => {
        const alert = events.findLast(e => e.type === 'security_alert')
        if (!alert) return

        setVisibleAlert(alert)
        const timer = setTimeout(() => setVisibleAlert(null), 4000)
        return () => clearTimeout(timer)
    }, [events.filter(e => e.type === 'security_alert').length])

    if (!visibleAlert) return null

    const threatScore = visibleAlert.threat_score ?? 0
    const level = threatScore >= 7 ? 'HIGH' : threatScore >= 4 ? 'MEDIUM' : 'LOW'

    return (
        <div className="alert-banner">
            <span className="alert-icon">🚨</span>
            <div>
                <div style={{ fontSize: '0.7rem', opacity: 0.7, marginBottom: 2, letterSpacing: '1px' }}>
                    THREAT {level} · Score {threatScore.toFixed(1)}/10
                </div>
                <div>{visibleAlert.text}</div>
                {visibleAlert.zone_alerts?.length > 0 && (
                    <div style={{ fontSize: '0.72rem', opacity: 0.65, marginTop: 2 }}>
                        ⚠ {visibleAlert.zone_alerts[0]}
                    </div>
                )}
            </div>
        </div>
    )
}
