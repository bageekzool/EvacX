import { useEffect, useState } from 'react'
import { Activity, BarChart3, Layers } from 'lucide-react'
import SimulationResults from './SimulationResults'
import AnalysisPage from './AnalysisPage'
import './App.css'

type Scenario = {
  id: string
  hazard_type: string
  intensities: number[]
}

type Page = 'Simülasyon' | 'Analizler' | 'Senaryolar'

const labels: Record<string, string> = {
  fire_increasing_v1: 'Yangın - Artan Risk',
  fire_recovery_v1: 'Yangın - İyileşen Risk',
  fire_fluctuating_v1: 'Yangın - Dalgalanan Risk',
  flood_increasing_v1: 'Sel - Artan Risk',
  flood_recovery_v1: 'Sel - İyileşen Risk',
  flood_fluctuating_v1: 'Sel - Dalgalanan Risk',
}

export default function App() {
  const [page, setPage] = useState<Page>('Simülasyon')
  const [scenarios, setScenarios] = useState<Scenario[]>([])
  const [scenarioId, setScenarioId] = useState('fire_increasing_v1')
  const [step, setStep] = useState(0)
  const [radius, setRadius] = useState(600)
  const [riskWeight, setRiskWeight] = useState(60)
  const [algorithm, setAlgorithm] = useState('Dijkstra')
  const [policy, setPolicy] = useState('Threshold Based')
  const [threshold, setThreshold] = useState(5)
  const [error, setError] = useState('')

  useEffect(() => {
    const controller = new AbortController()

    fetch('/api/scenarios', {
      signal: controller.signal,
    })
      .then(response => {
        if (!response.ok) {
          throw new Error(`HTTP ${response.status}`)
        }
        return response.json()
      })
      .then(data => setScenarios(data.scenarios))
      .catch(err => {
        if (err.name !== 'AbortError') {
          setError(String(err))
        }
      })

    return () => controller.abort()
  }, [])

  return (
    <div className="app">

      <header className="navbar">
        <div className="brand">Evac<span>X</span></div>

        <nav>
          {([
            ['Simülasyon', Activity],
            ['Analizler', BarChart3],
            ['Senaryolar', Layers],
          ] as const).map(([name, Icon]) => (
            <button
              key={name}
              className={page === name ? 'active' : ''}
              onClick={() => setPage(name)}
            >
              <Icon size={18} />
              {name}
            </button>
          ))}
        </nav>

        <span className="connection">
          Akademik Demo
        </span>
      </header>

      {error && <p className="error">{error}</p>}

      <main hidden={page !== 'Simülasyon'}>

        <div className="simulation">

          <aside className="panel settings">

            <h2>Simülasyon Ayarları</h2>

            <label>Afet Senaryosu</label>

            <select
              value={scenarioId}
              onChange={e => setScenarioId(e.target.value)}
            >
              {scenarios.map(item => (
                <option key={item.id} value={item.id}>
                  {labels[item.id] ?? item.id}
                </option>
              ))}
            </select>

            <label>Zaman Adımı — T{step}</label>
            <input
              type="range"
              min={0}
              max={6}
              value={step}
              onChange={e => setStep(Number(e.target.value))}
            />

            <label>Sentetik Etki Alanı — {radius} m</label>
            <input
              type="range"
              min={100}
              max={2000}
              step={100}
              value={radius}
              onChange={e => setRadius(Number(e.target.value))}
            />

            <hr />

            <details>
              <summary>Model Ayarları</summary>

              <label>Algoritma</label>

              <select
                value={algorithm}
                onChange={e => setAlgorithm(e.target.value)}
              >
                <option>Dijkstra</option>
                <option>A*</option>
              </select>

              <label>Karar Politikası</label>

              <select
                value={policy}
                onChange={e => setPolicy(e.target.value)}
              >
                <option>Always Best</option>
                <option>Threshold Based</option>
              </select>

              <label>Risk Ağırlığı — %{riskWeight}</label>

              <input
                type="range"
                min={0}
                max={100}
                step={5}
                value={riskWeight}
                onChange={e => setRiskWeight(Number(e.target.value))}
              />

              <small>
                Mesafe ağırlığı: %{100 - riskWeight}
              </small>

              <label>Değişim Eşiği — %{threshold}</label>

              <input
                type="range"
                min={0}
                max={20}
                value={threshold}
                disabled={policy === 'Always Best'}
                onChange={e => setThreshold(Number(e.target.value))}
              />

            </details>

          </aside>

          <section className="workspace">

            <SimulationResults
              scenarioId={scenarioId}
              step={step}
              radius={radius}
              riskWeight={riskWeight}
              algorithm={algorithm}
              policy={policy}
              threshold={threshold}
            />

          </section>

        </div>

      </main>

      {page === 'Analizler' && <AnalysisPage />}

      {page === 'Senaryolar' && (
        <section className="panel content-page">

          <h2>Afet Senaryoları</h2>

          <div className="table-scroll">
            <table>
              <thead>
                <tr>
                  <th>Senaryo</th>
                  {Array.from({ length: 7 }, (_, i) => (
                    <th key={i}>T{i}</th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {scenarios.map(item => (
                  <tr key={item.id}>
                    <td>{labels[item.id] ?? item.id}</td>
                    {item.intensities.map((value, i) => (
                      <td key={i}>{value.toFixed(2)}</td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

        </section>
      )}

      <footer>
        EvacX · Akademik simülasyon · Gerçek afet verisi değildir.
      </footer>

    </div>
  )
}
