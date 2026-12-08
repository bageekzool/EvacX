import AnalysisPage from './AnalysisPage'
import SimulationResults from './SimulationResults'
import { useEffect, useState } from 'react'
import {
  MapContainer,
  TileLayer,
  Circle,
  CircleMarker,
  Tooltip,
  useMapEvents,
} from 'react-leaflet'
import {
  Map,
  BarChart3,
  Layers,
  RotateCcw,
  Activity,
} from 'lucide-react'

import 'leaflet/dist/leaflet.css'
import './App.css'

type Point = [number, number]

type Scenario = {
  id: string
  hazard_type: string
  intensities: number[]
}

type Page = 'Simülasyon' | 'Analizler' | 'Senaryolar'

const API = 'http://127.0.0.1:8000/api'

const CENTER: Point = [39.1458, 34.1619]

const LABELS: Record<string, string> = {
  fire_increasing_v1: 'Yangın - Artan Risk',
  fire_recovery_v1: 'Yangın - İyileşen Risk',
  fire_fluctuating_v1: 'Yangın - Dalgalanan Risk',
  flood_increasing_v1: 'Sel - Artan Risk',
  flood_recovery_v1: 'Sel - İyileşen Risk',
  flood_fluctuating_v1: 'Sel - Dalgalanan Risk',
}

function MapEvents({
  onSelect,
  visible,
}: {
  onSelect: (point: Point) => void
  visible: boolean
}) {
  const map = useMapEvents({
    click(event) {
      onSelect([
        event.latlng.lat,
        event.latlng.lng,
      ])
    },
  })

  useEffect(() => {
    if (visible) {
      const id = requestAnimationFrame(() => {
        map.invalidateSize()
      })

      return () => cancelAnimationFrame(id)
    }
  }, [map, visible])

  return null
}

function App() {
  const [page, setPage] = useState<Page>('Simülasyon')
  const [view, setView] = useState<
    'geographic' | 'synthetic'
  >('geographic')

  const [scenarios, setScenarios] = useState<Scenario[]>([])
  const [scenarioId, setScenarioId] = useState(
    'fire_increasing_v1'
  )

  const [step, setStep] = useState(0)
  const [radius, setRadius] = useState(600)
  const [riskWeight, setRiskWeight] = useState(60)
  const [algorithm, setAlgorithm] = useState('Dijkstra')
  const [policy, setPolicy] = useState('Threshold Based')
  const [threshold, setThreshold] = useState(5)

  const [points, setPoints] = useState<Point[]>([])
  const [apiStatus, setApiStatus] = useState('loading')
  const [error, setError] = useState('')

  useEffect(() => {
    const controller = new AbortController()

    fetch(`${API}/scenarios`, {
      signal: controller.signal,
    })
      .then(response => {
        if (!response.ok) {
          throw new Error(`HTTP ${response.status}`)
        }
        return response.json()
      })
      .then(data => {
        setScenarios(data.scenarios)
        setApiStatus('connected')
      })
      .catch(err => {
        if (err.name !== 'AbortError') {
          setApiStatus('error')
          setError(String(err))
        }
      })

    return () => controller.abort()
  }, [])

  const scenario = scenarios.find(
    item => item.id === scenarioId
  )

  const intensity = scenario?.intensities[step]

  function selectPoint(point: Point) {
    setPoints(previous =>
      previous.length < 2
        ? [...previous, point]
        : previous
    )
  }

  return (
    <div className="app">

      <header className="navbar">

        <div className="brand">
          Evac<span>X</span>
        </div>

        <nav>
          <button
            className={page === 'Simülasyon' ? 'active' : ''}
            onClick={() => setPage('Simülasyon')}
          >
            <Map size={18} />
            Simülasyon
          </button>

          <button
            className={page === 'Analizler' ? 'active' : ''}
            onClick={() => setPage('Analizler')}
          >
            <BarChart3 size={18} />
            Analizler
          </button>

          <button
            className={page === 'Senaryolar' ? 'active' : ''}
            onClick={() => setPage('Senaryolar')}
          >
            <Layers size={18} />
            Senaryolar
          </button>
        </nav>

        <div className={`connection ${apiStatus}`}>
          <span className="status-dot" />
          {apiStatus === 'connected'
            ? 'API Bağlı'
            : apiStatus === 'error'
              ? 'Bağlantı Hatası'
              : 'Bağlanıyor'}
        </div>

      </header>

      {error && <div className="error">{error}</div>}

      {page === 'Simülasyon' && (
        <main className="simulation">

          <aside className="panel settings">

            <h2>Simülasyon Ayarları</h2>

            <label>Afet Senaryosu</label>

            <select
              value={scenarioId}
              onChange={e => setScenarioId(e.target.value)}
              disabled={!scenarios.length}
            >
              {scenarios.map(item => (
                <option key={item.id} value={item.id}>
                  {LABELS[item.id] ?? item.id}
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

            <div className="range-labels">
              <span>T0</span>
              <span>T6</span>
            </div>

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

              <small>Mesafe ağırlığı: %{100 - riskWeight}</small>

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

            <hr />

            <button
              className="reset"
              onClick={() => setPoints([])}
            >
              <RotateCcw size={16} />
              Seçimi Temizle
            </button>

            <p className="muted">
              Akademik simülasyon — arayüz testi
            </p>

          </aside>

          <section className="workspace">

            <div className="view-switch">
              <button
                className={view === 'geographic' ? 'active' : ''}
                onClick={() => setView('geographic')}
              >
                Kırşehir Haritası
              </button>

              <button
                className={view === 'synthetic' ? 'active' : ''}
                onClick={() => setView('synthetic')}
              >
                Dinamik Optimizasyon
              </button>
            </div>

            <div className={
              view === 'geographic'
                ? 'metrics'
                : 'view-hidden'
            }>

              <div className="panel metric">
                <span>Zaman Adımı</span>
                <strong>T{step}</strong>
              </div>

              <div className="panel metric">
                <span>Risk Şiddeti</span>
                <strong>
                  {intensity === undefined
                    ? '—'
                    : intensity.toFixed(2)}
                </strong>
              </div>

              <div className="panel metric">
                <span>Seçilen Nokta</span>
                <strong>{points.length} / 2</strong>
              </div>

              <div className="panel metric">
                <span>Algoritma</span>
                <strong>{algorithm}</strong>
              </div>

            </div>

            <div className={
              view === 'geographic'
                ? 'panel map-panel'
                : 'view-hidden'
            }>

              <div className="map-header">
                <Activity size={18} />
                <strong>Kırşehir - Sentetik Senaryo</strong>
                <span className="muted">
                  Gerçek afet verisi değildir
                </span>
              </div>

              <MapContainer
                center={CENTER}
                zoom={14}
                preferCanvas={true}
                scrollWheelZoom={true}
                className="map-container"
              >

                <TileLayer
                  url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
                  attribution="&copy; OpenStreetMap contributors"
                />

                <MapEvents
                  onSelect={selectPoint}
                  visible={view === 'geographic'}
                />

                
                {/* EVACX_SCENARIO_PREVIEW */}

                {intensity !== undefined && intensity > 0 &&
                  [1, 0.65, 0.3].map(factor => (
                    <Circle
                      key={factor}
                      center={CENTER}
                      radius={radius * factor}
                      interactive={false}
                      pathOptions={{
                        color: scenarioId.startsWith('flood')
                          ? '#3b82f6'
                          : '#ef4444',
                        weight: 1,
                        opacity: 0.6,
                        fillOpacity: 0.14 * intensity,
                        dashArray: '6 4',
                      }}
                    />
                  ))
                }

                {points.map((point, index) => (
                  <CircleMarker
                    key={index}
                    center={point}
                    radius={8}
                    pathOptions={{
                      color: '#ffffff',
                      weight: 2,
                      fillColor: index === 0
                        ? '#14b8a6'
                        : '#3b82f6',
                      fillOpacity: 1,
                    }}
                  >
                    <Tooltip permanent>
                      Referans {index === 0 ? 'A' : 'B'}
                    </Tooltip>
                  </CircleMarker>
                ))}

              </MapContainer>

            </div>

          
            <div hidden={view !== "synthetic"}>
<SimulationResults
              scenarioId={scenarioId}
              step={step}
              radius={radius}
              riskWeight={riskWeight}
              algorithm={algorithm}
              policy={policy}
              threshold={threshold}
            />
            </div>

          </section>

        </main>
      )}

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
                    <td>{LABELS[item.id] ?? item.id}</td>
                    {item.intensities.map((value, i) => (
                      <td key={i}>{value.toFixed(2)}</td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          <p className="muted">
            Risk değerleri sentetik simülasyon verileridir.
          </p>

        </section>
      )}

      <footer>
        EvacX · Akademik Optimizasyon Projesi
      </footer>

    </div>
  )
}

export default App
