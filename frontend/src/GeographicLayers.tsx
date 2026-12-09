import { useEffect, useMemo, useState } from 'react'
import { Circle, Polyline } from 'react-leaflet'

type Point = [number, number]

type Category =
  | 'normal'
  | 'low'
  | 'medium'
  | 'high'
  | 'critical'

type Network = {
  nodes: number
  edges: number
  geometry: Point[][]
  center: Point
}

type Frame = {
  step: number
  intensity: number
  categories: Category[]
  counts: Record<Category, number>
}

type Props = {
  scenarioId: string
  radius: number
  step: number
}

const API = 'http://127.0.0.1:8000/api/geographic'

const COLORS: Record<Category, string> = {
  normal: '#64748b',
  low: '#eab308',
  medium: '#f97316',
  high: '#ef4444',
  critical: '#991b1b',
}

export default function GeographicLayers({
  scenarioId,
  radius,
  step,
}: Props) {

  const [network, setNetwork] =
    useState<Network | null>(null)

  const [study, setStudy] = useState<{
    signature: string
    frames: Frame[]
  } | null>(null)

  const signature = `${scenarioId}:${radius}`

  useEffect(() => {

    const controller = new AbortController()

    fetch(`${API}/network`, {
      signal: controller.signal,
    })
      .then(response => {
        if (!response.ok) {
          throw new Error(`HTTP ${response.status}`)
        }
        return response.json()
      })
      .then(setNetwork)
      .catch(error => {
        if (error.name !== 'AbortError') {
          console.error(error)
        }
      })

    return () => controller.abort()

  }, [])

  useEffect(() => {

    const controller = new AbortController()

    const params = new URLSearchParams({
      scenario_id: scenarioId,
      radius: String(radius),
    })

    const timer = window.setTimeout(() => {

      fetch(`${API}/risk-study?${params}`, {
        signal: controller.signal,
      })
        .then(response => {
          if (!response.ok) {
            throw new Error(`HTTP ${response.status}`)
          }
          return response.json()
        })
        .then(data => {
          setStudy({
            signature,
            frames: data.frames,
          })
        })
        .catch(error => {
          if (error.name !== 'AbortError') {
            console.error(error)
          }
        })

    }, 300)

    return () => {
      window.clearTimeout(timer)
      controller.abort()
    }

  }, [scenarioId, radius, signature])

  const frame =
    study?.signature === signature
      ? study.frames.find(item => item.step === step)
      : undefined

  const groups = useMemo(() => {

    const output: Record<Category, Point[][]> = {
      normal: [],
      low: [],
      medium: [],
      high: [],
      critical: [],
    }

    network?.geometry.forEach((edge, index) => {

      const category =
        frame?.categories[index] ?? 'normal'

      output[category].push(edge)

    })

    return output

  }, [network, frame])

  return (
    <>
      {network && frame && frame.intensity > 0 &&
        [1, 0.65, 0.3].map(factor => (
          <Circle
            key={`hazard-${factor}`}
            center={network.center}
            radius={radius * factor}
            interactive={false}
            pathOptions={{
              color: scenarioId.startsWith('flood')
                ? '#3b82f6'
                : '#ef4444',
              weight: 1,
              opacity: 0.6,
              fillOpacity: 0.14 * frame.intensity,
              dashArray: '6 4',
            }}
          />
        ))
      }

      {(Object.keys(COLORS) as Category[])
        .map(category => (
          <Polyline
            key={category}
            positions={groups[category]}
            pathOptions={{
              color: COLORS[category],
              weight: category === 'normal' ? 1.5 : 3,
              opacity: 0.85,
              interactive: false,
            }}
          />
        ))}
    </>
  )
}
