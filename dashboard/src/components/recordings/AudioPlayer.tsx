import { useEffect, useRef, useState } from 'react'
import WaveSurfer from 'wavesurfer.js'
import { recordingApi } from '../../services/api'
import type { Recording } from '../../types'
import Spinner from '../common/Spinner'
import { Play, Pause, X, Volume2 } from 'lucide-react'
import { format } from 'date-fns'

export default function AudioPlayer({
  recording,
  onClose,
}: {
  recording: Recording
  onClose: () => void
}) {
  const waveRef = useRef<HTMLDivElement>(null)
  const wavesurfer = useRef<WaveSurfer | null>(null)
  const [isPlaying, setIsPlaying] = useState(false)
  const [isLoading, setIsLoading] = useState(true)
  const [error, setError] = useState('')
  const [currentTime, setCurrentTime] = useState(0)
  const [volume, setVolume] = useState(1)

  useEffect(() => {
    if (!waveRef.current) return

    const ws = WaveSurfer.create({
      container: waveRef.current,
      waveColor: '#d1fae5',
      progressColor: '#14b8a6',
      cursorColor: '#0d9488',
      height: 56,
      barWidth: 2,
      barRadius: 1,
    })

    wavesurfer.current = ws

    ws.on('play', () => setIsPlaying(true))
    ws.on('pause', () => setIsPlaying(false))
    ws.on('timeupdate', t => setCurrentTime(t))

    // Fetch stream URL and load
    recordingApi.streamUrl(recording.id)
      .then(({ stream_url }) => ws.load(stream_url))
      .then(() => setIsLoading(false))
      .catch(() => setError('Failed to load audio'))

    return () => ws.destroy()
  }, [recording.id])

  const togglePlay = () => wavesurfer.current?.playPause()
  const handleVolume = (e: React.ChangeEvent<HTMLInputElement>) => {
    const v = parseFloat(e.target.value)
    setVolume(v)
    wavesurfer.current?.setVolume(v)
  }

  const formatTime = (s: number) => {
    const m = Math.floor(s / 60)
    return `${m}:${String(Math.floor(s % 60)).padStart(2, '0')}`
  }

  return (
    <div className="bg-white border border-brand-200 rounded-xl p-4 shadow-sm">
      <div className="flex items-start justify-between mb-3">
        <div>
          <p className="font-semibold text-gray-900 text-sm">
            {recording.contact_name ?? recording.phone_number}
          </p>
          <p className="text-xs text-gray-500">
            {format(new Date(recording.recorded_at), 'dd MMM yyyy HH:mm')} · {recording.direction}
          </p>
        </div>
        <button onClick={onClose} className="text-gray-400 hover:text-gray-700">
          <X size={18} />
        </button>
      </div>

      {error ? (
        <p className="text-red-500 text-sm">{error}</p>
      ) : (
        <div className="flex items-center gap-3">
          <button
            onClick={togglePlay}
            disabled={isLoading}
            className="shrink-0 w-9 h-9 rounded-full bg-brand-500 hover:bg-brand-600 disabled:opacity-50 flex items-center justify-center text-white"
          >
            {isLoading ? (
              <Spinner className="h-4 w-4 text-white" />
            ) : isPlaying ? (
              <Pause size={16} />
            ) : (
              <Play size={16} className="ml-0.5" />
            )}
          </button>

          <div className="flex-1" ref={waveRef} />

          <span className="text-xs text-gray-500 font-mono w-10 text-right">
            {formatTime(currentTime)}
          </span>

          <div className="flex items-center gap-1.5 shrink-0">
            <Volume2 size={14} className="text-gray-400" />
            <input
              type="range"
              min={0}
              max={1}
              step={0.05}
              value={volume}
              onChange={handleVolume}
              className="w-20 accent-brand-500"
            />
          </div>
        </div>
      )}
    </div>
  )
}
