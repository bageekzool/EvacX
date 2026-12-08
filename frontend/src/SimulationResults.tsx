import { useEffect, useState } from 'react'

import SyntheticNetwork, {
  type NetworkData,
  type NetworkFrame,
} from './SyntheticNetwork'

type Props = {
  scenarioId: string
  step: number
  radius: number
  riskWeight: number
  algorithm: string
  policy: string
  threshold: number
}

type RecordData = {
  step: number
  intensity: number
  distance_m: number | null
  objective: number | null
  optimal_objective: number | null
  objective_gap: number | null
  maximum_risk: number | null
  runtime_ms: number
  available: boolean
  switch: boolean
  event: string
}

type ResultData = {
  network: NetworkData
  frames: NetworkFrame[]
  records: RecordData[]
  abstract_network: boolean
}

const API = 'http://127.0.0.1:8000/api'

function format(value: number | null, digits = 2) {
  return value === null ? '—' : value.toFixed(digits)
}

export default function SimulationResults(props: Props) {

  const [network, setNetwork] = useState<NetworkData | null>(null)

  const [source, setSource] = useState<number | null>(null)
  const [target, setTarget] = useState<number | null>(null)

  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  const [result, setResult] = useState<{
    signature: string
    data: ResultData
  } | null>(null)

  useEffect(() => {
    const controller = new AbortController()

    fetch(`${API}/simulation/run`, {
      signal: controller.signal,
    })
      .then(response => {
        if (!response.ok) {
          throw new Error(`HTTP ${response.status}`)
        }
        return response.json()
      })
      .then((data: ResultData) => {
        if (!data.abstract_network || !data.network) {
          throw new Error('Geçersiz ağ verisi.')
        }
        setNetwork(data.network)
      })
      .catch(err => {
        if (err.name !== 'AbortError') {
          setError(String(err))
        }
      })

    return () => controller.abort()
  }, [])

  function selectNode(index: number) {
    setResult(null)
    setError('')

    if (source === null || target !== null) {
      setSource(index)
      setTarget(null)
    } else if (index !== source) {
      setTarget(index)
    }
  }

  function reset() {
    setSource(null)
    setTarget(null)
    setResult(null)
    setError('')
  }

  const params = new URLSearchParams({
    scenario_id: props.scenarioId,
    source_index: String(source ?? 0),
    target_index: String(target ?? 399),
    radius: String(props.radius),
    risk_weight: String(props.riskWeight / 100),
    algorithm: props.algorithm,
    policy: props.policy,
    threshold: String(props.threshold / 100),
  })

  const signature = params.toString()

  const activeResult =
    result?.signature === signature
      ? result.data : null

  const current = activeResult?.records.find(
    record => record.step === props.step
  )

  const frame = activeResult?.frames.find(
    item => item.step === props.step
  )

  const switches = activeResult?.records.filter(
    item => item.step <= props.step && item.switch
  ).length ?? 0

  async function runSimulation() {

    if (source === null || target === null) return

    setLoading(true)
    setError('')

    try {
      const response = await fetch(
        `${API}/simulation/run?${signature}`
      )

      if (!response.ok) {
        throw new Error(`HTTP ${response.status}`)
      }

      const data: ResultData = await response.json()

      if (
        !data.abstract_network ||
        !data.network ||
        data.frames?.length !== 7 ||
        data.records?.length !== 7
      ) {
        throw new Error('Eksik simülasyon sonucu.')
      }

      setNetwork(data.network)
      setResult({ signature, data })

    } catch (err) {
      setError(String(err))
    } finally {
      setLoading(false)
    }
  }

  return (
    <section className="panel engine-results">

      <h2>Dinamik Optimizasyon</h2>

      <p className="muted">
        {source === null
          ? 'Başlangıç düğümünü seçiniz.'
          : target === null
            ? 'Hedef düğümünü seçiniz.'
            : `Başlangıç: ${source} | Hedef: ${target}`}
      </p>

      <div className="simulation-actions">

        <button
          className="reset"
          disabled={
            loading ||
            source === null ||
            target === null
          }
          onClick={runSimulation}
        >
          {loading
            ? 'Hesaplanıyor...'
            : 'Simülasyonu Başlat'}
        </button>

        <button
          className="reset"
          disabled={loading}
          onClick={reset}
        >
          Seçimi Temizle
        </button>

      </div>

      {error && <p className="error">{error}</p>}

      {result && !activeResult && (
        <p className="muted">
          Ayarlar değişti. Simülasyonu yeniden başlatınız.
        </p>
      )}

      {current && (
        <>

          <div className="metrics">

            {[
              ['Model Mesafesi',
                `${format(current.distance_m)} m`],
              ['Amaç Değeri',
                format(current.objective, 4)],
              ['Arama Süresi',
                `${format(current.runtime_ms, 3)} ms`],
              ['Çözüm Değişimi', switches],
            ].map(([label, value]) => (
              <div
                key={label}
                className="panel metric"
              >
                <span>{label}</span>
                <strong>{value}</strong>
              </div>
            ))}

          </div>

          <p className="muted">
            Optimalite farkı:
            {' '}{format(current.objective_gap, 6)}
            {' | '}
            Maksimum risk:
            {' '}{format(current.maximum_risk, 4)}
            {' | '}
            {current.available
              ? 'Çözüm mevcut'
              : 'Çözüm bulunamadı'}
          </p>

        </>
      )}

      {network ? (
        <SyntheticNetwork
          network={{
            ...network,
            radius: props.radius,
          }}
          frame={frame}
          source={source}
          target={target}
          onSelect={index => {
            if (!loading) selectNode(index)
          }}
        />
      ) : (
        <p>Ağ yükleniyor...</p>
      )}

      {activeResult && (
        <details>

          <summary>Zamansal Sonuçlar</summary>

          <div className="table-scroll">
            <table>
              <thead>
                <tr>
                  <th>Zaman</th>
                  <th>Risk</th>
                  <th>Mesafe (m)</th>
                  <th>Amaç Değeri</th>
                  <th>Değişim</th>
                </tr>
              </thead>

              <tbody>
                {activeResult.records.map(item => (
                  <tr
                    key={item.step}
                    className={
                      item.step === props.step
                        ? 'selected-row' : ''
                    }
                  >
                    <td>T{item.step}</td>
                    <td>{item.intensity.toFixed(2)}</td>
                    <td>{format(item.distance_m)}</td>
                    <td>{format(item.objective, 4)}</td>
                    <td>{item.switch ? 'Evet' : 'Hayır'}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

        </details>
      )}

      <p className="muted">
        Akademik simülasyon · Sentetik deney ağı
      </p>

    </section>
  )
}
