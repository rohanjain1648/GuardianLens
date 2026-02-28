import { useEffect, useRef } from 'react'
import type { AgentMode } from './ModeSelector'
import type { AgentEvent } from '../hooks/useAgentCall'

const MODE_COLOR: Record<AgentMode, string> = {
    coach: '#00e676',
    sentinel: '#ff1744',
    companion: '#2979ff',
    body_language: '#d500f9',
}

interface Props {
    mode: AgentMode
    onLeave: () => void
    events: AgentEvent[]
    isSpeaking: boolean
}

export default function VideoCall({ mode, onLeave, events, isSpeaking }: Props) {
    const videoRef = useRef<HTMLVideoElement>(null)
    const canvasRef = useRef<HTMLCanvasElement>(null)
    const streamRef = useRef<MediaStream | null>(null)

    /* Start webcam */
    useEffect(() => {
        navigator.mediaDevices.getUserMedia({ video: true, audio: false })
            .then(stream => {
                streamRef.current = stream
                if (videoRef.current) {
                    videoRef.current.srcObject = stream
                }
            })
            .catch(err => console.error('[VideoCall] Camera error:', err))

        return () => {
            streamRef.current?.getTracks().forEach(t => t.stop())
        }
    }, [])

    /* Draw YOLO bounding boxes from sentinel events */
    useEffect(() => {
        if (mode !== 'sentinel') return
        const canvas = canvasRef.current
        const video = videoRef.current
        if (!canvas || !video) return
        const ctx = canvas.getContext('2d')!

        const draw = () => {
            canvas.width = video.videoWidth || 640
            canvas.height = video.videoHeight || 480
            ctx.clearRect(0, 0, canvas.width, canvas.height)

            const latest = events.findLast(e => e.type === 'sentinel_status' || e.type === 'security_alert')
            if (latest?.bounding_boxes) {
                latest.bounding_boxes.forEach((box: any) => {
                    const [x1, y1, x2, y2] = box.bbox
                    ctx.strokeStyle = '#ff1744'
                    ctx.lineWidth = 2
                    ctx.strokeRect(x1, y1, x2 - x1, y2 - y1)
                    ctx.fillStyle = 'rgba(255,23,68,0.15)'
                    ctx.fillRect(x1, y1, x2 - x1, y2 - y1)
                    ctx.fillStyle = '#ff1744'
                    ctx.font = '12px JetBrains Mono, monospace'
                    ctx.fillText(`${box.class} ${(box.confidence * 100).toFixed(0)}%`, x1 + 4, y1 - 6)
                })
            }
        }
        const id = setInterval(draw, 200)
        return () => clearInterval(id)
    }, [mode, events])

    const color = MODE_COLOR[mode]
    const modeLabel = {
        coach: '🏋️ Sport Coach',
        sentinel: '🔒 Smart Sentinel',
        companion: '👁️ Accessibility Companion',
        body_language: '🧠 Body Language Translator',
    }[mode]

    return (
        <div className="video-container">
            <video ref={videoRef} autoPlay playsInline muted style={{ transform: 'scaleX(-1)' }} />
            <canvas ref={canvasRef} className="video-overlay-canvas" />

            {/* AI watching badge */}
            <div className="ai-watching-badge">
                <span className="ai-dot" style={{ background: color }} />
                <span style={{ color }}>AI Watching</span>
                <span style={{ opacity: 0.5, margin: '0 4px' }}>·</span>
                <span style={{ color: 'rgba(255,255,255,0.6)', fontSize: '0.72rem' }}>{modeLabel}</span>
                {isSpeaking && (
                    <div className="waveform" style={{ color, marginLeft: 6 }}>
                        {[1, 2, 3, 4, 5].map(i => <div key={i} className="wave-bar" />)}
                    </div>
                )}
            </div>

            {/* Leave button */}
            <div className="video-actions">
                <button className="btn-leave" onClick={onLeave}>⏹ End Session</button>
            </div>
        </div>
    )
}
