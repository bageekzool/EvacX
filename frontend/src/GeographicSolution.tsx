import { Polyline } from 'react-leaflet'
import type { useGeographicStudy, GeographicFrame } from './useGeographicStudy'

type Study = ReturnType<typeof useGeographicStudy>

function format(value: number | null, digits = 2) {
  return value === null ? '—' : value.toFixed(digits)
}

export function GeographicRunControls({
  study,
}: {
  study: Study
}) {

  return (
    <div className="geographic-run-controls">

      <button
        className="reset"
        onClick={study.run}
        disabled={!study.ready || study.loading}
      >
        {study.loading
          ? 'Hesaplanıyor...'
          : 'Simülasyonu Başlat'}
      </button>

      {!study.ready && (
        <p className="muted">
          Haritada iki farklı referans noktası seçiniz.
        </p>
      )}

      {study.stale && (
        <p className="muted">
          Ayarlar değişti. Simülasyonu yeniden başlatınız.
        </p>
      )}

      {study.error && (
        <p className="error">{study.error}</p>
      )}

    </div>
  )
}

export function GeographicSolutionLayer({
  frame,
}: {
  frame?: GeographicFrame
}) {

  if (!frame?.available) return null

  return (
    <>
      <Polyline
        positions={frame.geometry}
        pathOptions={{
          color: '#ffffff',
          weight: 9,
          opacity: 0.95,
          interactive: false,
        }}
      />

      <Polyline
        positions={frame.geometry}
        pathOptions={{
          color: '#a855f7',
          weight: 6,
          opacity: 1,
          interactive: false,
        }}
      />
    </>
  )
}

export function GeographicMetrics({
  study,
}: {
  study: Study
}) {

  const frame = study.frame

  if (!frame) return null

  return (
    <div className="geographic-results">

      <h3>T{frame.step} — Akademik Model Sonuçları</h3>

      <div className="metrics">

        {[
          ['Model Mesafesi',
            `${format(frame.distance_m)} m`],
          ['Amaç Değeri',
            format(frame.objective, 4)],
          ['Arama Süresi',
            `${format(frame.runtime_ms, 3)} ms`],
          ['Çözüm Değişimi',
            frame.switches],
        ].map(([label, value]) => (
          <div className="panel metric" key={label}>
            <span>{label}</span>
            <strong>{value}</strong>
          </div>
        ))}

      </div>

      <p className="muted">
        Optimalite farkı:
        {' '}{format(frame.objective_gap, 6)}
        {' | '}
        Maksimum risk:
        {' '}{format(frame.maximum_risk, 4)}
        {' | '}
        Zorunlu değişim: {frame.forced_switches}
      </p>

      {!frame.available && (
        <p className="error">
          Bu sentetik senaryoda uygun çözüm bulunamadı.
        </p>
      )}

      <div className="network-legend">
        <span>
          <i style={{ backgroundColor: '#a855f7' }} />
          Akademik Model Çözümü
        </span>
        <span>
          <i style={{ backgroundColor: '#64748b' }} />
          Normal
        </span>
        <span>
          <i style={{ backgroundColor: '#eab308' }} />
          Düşük Risk
        </span>
        <span>
          <i style={{ backgroundColor: '#f97316' }} />
          Orta Risk
        </span>
        <span>
          <i style={{ backgroundColor: '#ef4444' }} />
          Yüksek Risk
        </span>
        <span>
          <i style={{ backgroundColor: '#991b1b' }} />
          Kritik Risk
        </span>
      </div>

    </div>
  )
}
