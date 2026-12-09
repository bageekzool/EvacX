import { useState } from 'react'

type Point = [number, number]

type Settings = {
  points: Point[]
  scenarioId: string
  radius: number
  riskWeight: number
  algorithm: string
  policy: string
  threshold: number
  step: number
}

export type GeographicFrame = {
  step: number
  intensity: number
  available: boolean
  distance_m: number | null
  objective: number | null
  optimal_objective: number | null
  objective_gap: number | null
  maximum_risk: number | null
  runtime_ms: number
  switches: number
  forced_switches: number
  geometry: Point[][]
}

type GeographicResponse = {
  frames: GeographicFrame[]
  simulation_only: boolean
}

export function useGeographicStudy(settings: Settings) {

  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  const [result, setResult] = useState<{
    signature: string
    data: GeographicResponse
  } | null>(null)

  const params = new URLSearchParams({
    a_lat: String(settings.points[0]?.[0] ?? ''),
    a_lon: String(settings.points[0]?.[1] ?? ''),
    b_lat: String(settings.points[1]?.[0] ?? ''),
    b_lon: String(settings.points[1]?.[1] ?? ''),
    scenario_id: settings.scenarioId,
    radius: String(settings.radius),
    risk_weight: String(settings.riskWeight / 100),
    algorithm: settings.algorithm,
    policy: settings.policy,
    threshold: String(settings.threshold / 100),
  })

  const signature = params.toString()

  const ready = settings.points.length === 2

  const active =
    ready && result?.signature === signature
      ? result.data
      : null

  const frame = active?.frames.find(
    item => item.step === settings.step
  )

  async function run() {

    if (!ready || loading) return

    setLoading(true)
    setError('')

    try {

      const response = await fetch(
        'http://127.0.0.1:8000/api/geographic/simulate?'
        + signature
      )

      const data = await response.json()

      if (!response.ok) {
        throw new Error(
          typeof data.detail === 'string'
            ? data.detail
            : `HTTP ${response.status}`
        )
      }

      if (
        !data.simulation_only ||
        !Array.isArray(data.frames) ||
        data.frames.length !== 7
      ) {
        throw new Error('Eksik simülasyon sonucu.')
      }

      setResult({ signature, data })

    } catch (err) {
      setError(String(err))
    } finally {
      setLoading(false)
    }
  }

  return {
    ready,
    loading,
    error,
    frame,
    run,
    stale: ready && result !== null && active === null,
  }
}

