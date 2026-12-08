import SensitivityPanel from './SensitivityPanel'
import { useEffect, useState } from 'react'

type Algorithm = {
  mean_runtime_ms: number
  mean_expanded_nodes: number
}

type ScaleRecord = {
  scale: string
  nodes: number
  edges: number
  astar_heuristic: string
  maximum_objective_error: number
  algorithms: Record<string, Algorithm>
}

type IntegerRecord = {
  hazard: string
  intensity: number
  integer_programming: {
    objective: number
    mip_gap: number
  }
  dijkstra_objective: number
  astar_objective: number
  validation_passed: boolean
}

type AnalysisData = {
  scale: {
    problem_scales: number
    total_cases: number
    total_searches: number
    records: ScaleRecord[]
  }
  integer: {
    total_solves: number
    test_cases: number
    records: IntegerRecord[]
    validation_passed: boolean
  }
  geographic: {
    test_cases: number
    total_searches: number
    maximum_objective_error: number
    expanded_nodes_reduction_percent: number
    algorithms: Record<string, Algorithm>
  }
  policies: Record<string, string>[]
}

const SCALE_LABELS: Record<string, string> = {
  small: 'Küçük',
  medium: 'Orta',
  large: 'Büyük',
}


const POLICY_LABELS: Record<string, string> = {
  policy_id: 'Karar Politikas\u0131',
  total_steps: 'Toplam Ad\u0131m',
  available_steps: 'Uygun Ad\u0131m',
  switches: '\u00c7\u00f6z\u00fcm De\u011fi\u015fimi',
  total_selected_cost: 'Toplam Se\u00e7ilen Maliyet',
  total_optimal_cost: 'Toplam Optimal Maliyet',
  total_objective_gap: 'Toplam Optimalite Fark\u0131',
  pooled_relative_gap_percent: 'G\u00f6reli Fark (%)',
}

function displayValue(value: string) {
  if (value === '') return '—'

  const number = Number(value)

  return Number.isFinite(number)
    ? Number.isInteger(number)
      ? number.toString()
      : number.toFixed(4)
    : value
}

export default function AnalysisPage() {
  const [data, setData] = useState<AnalysisData | null>(null)
  const [error, setError] = useState('')

  useEffect(() => {
    const controller = new AbortController()

    fetch('http://127.0.0.1:8000/api/analysis', {
      signal: controller.signal,
    })
      .then(response => {
        if (!response.ok) {
          throw new Error(`HTTP ${response.status}`)
        }

        return response.json()
      })
      .then(setData)
      .catch(err => {
        if (err.name !== 'AbortError') {
          setError(String(err))
        }
      })

    return () => controller.abort()
  }, [])

  if (error) {
    return <p className="error">{error}</p>
  }

  if (!data) {
    return <p>Deney sonuçları yükleniyor...</p>
  }

  const { scale, integer, geographic, policies } = data

  const policyColumns = Object.keys(policies[0] ?? {})

  const maximumNodes = Math.max(
    1,
    ...Object.values(geographic.algorithms)
      .map(item => item.mean_expanded_nodes)
  )

  return (
    <div className="analysis-page">

      <div className="analysis-heading">
        <h2>Performans ve Model Doğrulama</h2>
        <p className="muted">
          Kaydedilmiş deney sonuçları
        </p>
      </div>

      <div className="metrics">
        {[
          ['Problem Ölçeği', scale.problem_scales],
          ['Ölçek Aramaları', scale.total_searches],
          ['MILP Doğrulaması', integer.total_solves],
          ['Maksimum Amaç Hatası',
            geographic.maximum_objective_error.toFixed(6)],
        ].map(([label, value]) => (
          <div className="panel metric" key={label}>
            <span>{label}</span>
            <strong>{value}</strong>
          </div>
        ))}
      </div>

      <section className="panel analysis-section">

        <h3>1. Algoritma Karşılaştırması</h3>

        <p className="muted">
          Coğrafi ağ · 100 test durumu · 200 arama
          · Başlangıç risk koşulları
        </p>

        <div className="table-scroll">
          <table>
            <thead>
              <tr>
                <th>Algoritma</th>
                <th>Ortalama Süre (ms)</th>
                <th>Genişletilen Düğüm</th>
              </tr>
            </thead>

            <tbody>
              {Object.entries(geographic.algorithms)
                .map(([name, item]) => (
                  <tr key={name}>
                    <td>{name}</td>
                    <td>{item.mean_runtime_ms.toFixed(3)}</td>
                    <td>{item.mean_expanded_nodes.toFixed(2)}</td>
                  </tr>
                ))}
            </tbody>
          </table>
        </div>

        <h4>Ortalama Genişletilen Düğüm Sayısı</h4>

        {Object.entries(geographic.algorithms)
          .map(([name, item], index) => (
            <div className="analysis-bar-row" key={name}>

              <span>{name}</span>

              <div className="analysis-bar-track">
                <div
                  className="analysis-bar-fill"
                  style={{
                    width: `${100 *
                      item.mean_expanded_nodes /
                      maximumNodes}%`,
                    background: index === 0
                      ? '#64748b'
                      : '#2dd4bf',
                  }}
                />
              </div>

              <strong>
                {item.mean_expanded_nodes.toFixed(2)}
              </strong>

            </div>
          ))}

        <p className="analysis-note">
          A* algoritması genişletilen düğüm sayısını
          {' %'}
          {geographic.expanded_nodes_reduction_percent
            .toFixed(2)}
          {' '}azaltmıştır. Ancak bu deneyde
          Dijkstra daha düşük ortalama çalışma
          süresi göstermiştir.
        </p>

      </section>

      <section className="panel analysis-section">

        <h3>2. Problem Ölçeği Analizi</h3>

        <p className="muted">
          60 test durumu · 360 arama · NetworkX referansı
        </p>

        <div className="table-scroll">
          <table>
            <thead>
              <tr>
                <th>Ölçek</th>
                <th>Düğüm</th>
                <th>Kenar</th>
                <th>Dijkstra (ms)</th>
                <th>A* (ms)</th>
                <th>Dijkstra Düğüm</th>
                <th>A* Düğüm</th>
                <th>Amaç Hatası</th>
              </tr>
            </thead>

            <tbody>
              {scale.records.map(item => (
                <tr key={item.scale}>
                  <td>{SCALE_LABELS[item.scale]}</td>
                  <td>{item.nodes}</td>
                  <td>{item.edges}</td>
                  <td>
                    {item.algorithms.Dijkstra
                      .mean_runtime_ms.toFixed(3)}
                  </td>
                  <td>
                    {item.algorithms['A*']
                      .mean_runtime_ms.toFixed(3)}
                  </td>
                  <td>
                    {item.algorithms.Dijkstra
                      .mean_expanded_nodes.toFixed(2)}
                  </td>
                  <td>
                    {item.algorithms['A*']
                      .mean_expanded_nodes.toFixed(2)}
                  </td>
                  <td>
                    {item.maximum_objective_error.toFixed(6)}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>

        <p className="analysis-note">
          Küçük ağda sıfır sezgisel değer,
          orta ve büyük ağlarda önbellekli
          coğrafi sezgisel yöntem kullanılmıştır.
          Risk değerleri sıfırdır.
        </p>

      </section>

      <section className="panel analysis-section">

        <h3>3. Tam Sayılı Programlama Doğrulaması</h3>

        <p className="muted">
          Binary Integer Linear Programming
          · SciPy milp / HiGHS · 18 çözüm
        </p>

        <div className="table-scroll">
          <table>
            <thead>
              <tr>
                <th>Afet</th>
                <th>Risk Şiddeti</th>
                <th>MILP</th>
                <th>Dijkstra</th>
                <th>A*</th>
                <th>MIP Gap</th>
                <th>Doğrulama</th>
              </tr>
            </thead>

            <tbody>
              {integer.records.map(item => (
                <tr key={`${item.hazard}-${item.intensity}`}>

                  <td>
                    {item.hazard === 'synthetic_fire'
                      ? 'Yangın' : 'Sel'}
                  </td>

                  <td>{item.intensity.toFixed(2)}</td>

                  <td>
                    {item.integer_programming.objective
                      .toFixed(4)}
                  </td>

                  <td>{item.dijkstra_objective.toFixed(4)}</td>

                  <td>{item.astar_objective.toFixed(4)}</td>

                  <td>
                    {item.integer_programming.mip_gap
                      .toFixed(6)}
                  </td>

                  <td className={
                    item.validation_passed
                      ? 'validation-pass' : ''
                  }>
                    {item.validation_passed
                      ? 'PASS' : 'FAIL'}
                  </td>

                </tr>
              ))}
            </tbody>
          </table>
        </div>

        <p className="analysis-note">
          Altı kontrollü sentetik test durumunda
          üç optimizasyon yöntemi karşılaştırılmıştır.
          Amaç fonksiyonu değerleri eşleşmektedir.
        </p>

      </section>

      <section className="panel analysis-section">

        <h3>4. Karar Politikalarının Karşılaştırılması</h3>

        <p className="muted">
          Arşivlenmiş sentetik simülasyon deneyleri
        </p>

        <div className="table-scroll">
          <table>
            <thead>
              <tr>
                {policyColumns.map(column => (
                  <th key={column}>
                    {POLICY_LABELS[column] ?? column}
                  </th>
                ))}
              </tr>
            </thead>

            <tbody>
              {policies.map((item, index) => (
                <tr key={index}>
                  {policyColumns.map(column => (
                    <td key={column}>
                      {displayValue(item[column] ?? '')}
                    </td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>

      </section>

      <SensitivityPanel />

      <p className="muted">
        Tüm sonuçlar akademik deneylere aittir.
        Gerçek afet koşullarında doğrulanmamıştır.
      </p>

    </div>
  )
}
