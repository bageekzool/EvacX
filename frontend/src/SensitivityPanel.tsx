import { useEffect, useState } from 'react'

type RecordData = {
  experiment: string
  risk_weight: number
  radius_m: number
  threshold: number
  available_steps: number
  total_steps: number
  switches: number
  mean_distance_m: number | null
  pooled_relative_gap_percent: number | null
  mean_runtime_ms: number
}

const labels: Record<string, string> = {
  baseline: 'Referans',
  risk_weight_40: 'Risk %40',
  risk_weight_80: 'Risk %80',
  radius_300: 'Etki Alan\u0131 300 m',
  radius_900: 'Etki Alan\u0131 900 m',
  threshold_0: 'E\u015fik %0',
  threshold_10: 'E\u015fik %10',
}

export default function SensitivityPanel() {
  const [rows, setRows] = useState<RecordData[]>([])
  const [error, setError] = useState('')

  useEffect(() => {
    const controller = new AbortController()

    fetch('/sensitivity_analysis.json', {
      signal: controller.signal,
    })
      .then(response => {
        if (!response.ok) {
          throw new Error(`HTTP ${response.status}`)
        }
        return response.json()
      })
      .then(data => setRows(data.records))
      .catch(err => {
        if (err.name !== 'AbortError') {
          setError(String(err))
        }
      })

    return () => controller.abort()
  }, [])

  return (
    <section className="panel analysis-section">

      <h3>5. Duyarlılık Analizi</h3>

      <p className="muted">
        3 parametre · 7 deney · 49 zaman adımı
        · Sabit sentetik başlangıç ve hedef
      </p>

      {error && <p className="error">{error}</p>}

      {!error && !rows.length && (
        <p>Deney sonuçları yükleniyor...</p>
      )}

      <div className="table-scroll">

        <table>
          <thead>
            <tr>
              <th>Deney</th>
              <th>Risk Ağırlığı</th>
              <th>Etki Alanı (m)</th>
              <th>Değişim Eşiği</th>
              <th>Uygun Adım</th>
              <th>Değişim</th>
              <th>Ort. Mesafe (m)</th>
              <th>Göreli Fark (%)</th>
            </tr>
          </thead>

          <tbody>

            {rows.map(row => (
              <tr
                key={row.experiment}
                className={
                  row.experiment === 'baseline'
                    ? 'selected-row' : ''
                }
              >
                <td>{labels[row.experiment]}</td>

                <td>
                  %{Math.round(row.risk_weight * 100)}
                </td>

                <td>{row.radius_m}</td>

                <td>
                  %{Math.round(row.threshold * 100)}
                </td>

                <td>
                  {row.available_steps}/{row.total_steps}
                </td>

                <td>{row.switches}</td>

                <td>
                  {row.mean_distance_m?.toFixed(2) ?? '—'}
                </td>

                <td>
                  {row.pooled_relative_gap_percent
                    ?.toFixed(4) ?? '—'}
                </td>

              </tr>
            ))}

          </tbody>
        </table>

      </div>

      <p className="analysis-note">
        Her deneyde yalnızca bir parametre değiştirilmiştir.
        Risk ağırlığı değiştiğinde amaç fonksiyonu da
        değiştiğinden mutlak maliyetler doğrudan
        karşılaştırılmamıştır.
        Sonuçlar tek bir sentetik başlangıç-hedef
        çiftiyle sınırlıdır.
      </p>

    </section>
  )
}
