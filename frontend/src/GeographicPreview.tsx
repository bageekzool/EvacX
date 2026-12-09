import { MapContainer, TileLayer } from 'react-leaflet'
import GeographicLayers from './GeographicLayers'
import 'leaflet/dist/leaflet.css'

type Props = {
  scenarioId: string
  radius: number
  step: number
}

export default function GeographicPreview(props: Props) {
  return (
    <section className="panel map-panel">

      <div className="map-header">
        <strong>Kırşehir — Akademik Coğrafi Görselleştirme</strong>
      </div>

      <MapContainer
        center={[39.1458, 34.1619]}
        zoom={14}
        preferCanvas={true}
        scrollWheelZoom={true}
        className="map-container"
      >
        <TileLayer
          url="https://tile.openstreetmap.org/{z}/{x}/{y}.png"
          attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
        />

        <GeographicLayers
          scenarioId={props.scenarioId}
          radius={props.radius}
          step={props.step}
        />

      </MapContainer>

      <div className="network-legend">
        {[
          ['#64748b', 'Normal'],
          ['#eab308', 'Düşük Risk'],
          ['#f97316', 'Orta Risk'],
          ['#ef4444', 'Yüksek Risk'],
          ['#991b1b', 'Kritik Risk'],
        ].map(([color, label]) => (
          <span key={label}>
            <i style={{ backgroundColor: color }} />
            {label}
          </span>
        ))}
      </div>

      <div className="geographic-description">
        3960 düğüm · 11271 yönlü kenar.
        Sentetik senaryo gösterimidir.
        Gerçek afet veya tahliye yönlendirmesi değildir.
      </div>

    </section>
  )
}
