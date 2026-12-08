export type NetworkData = {
  nodes: [number, number][]
  edges: [number, number][]
  source: number
  target: number
  center: [number, number]
  radius: number
}

export type NetworkFrame = {
  step: number
  intensity: number
  risks: number[]
  selected_edges: number[]
}

type Props = {
  network: NetworkData
  frame?: NetworkFrame
  source: number | null
  target: number | null
  onSelect: (index: number) => void
}

function riskColor(risk: number) {
  if (risk > 0.8) return '#991b1b'
  if (risk > 0.6) return '#ef4444'
  if (risk > 0.3) return '#f97316'
  if (risk > 0) return '#eab308'
  return '#475569'
}

export default function SyntheticNetwork({
  network,
  frame,
  source,
  target,
  onSelect,
}: Props) {

  const width = 1000
  const height = 600
  const padding = 35

  const xs = network.nodes.map(p => p[0])
  const ys = network.nodes.map(p => p[1])

  const minX = Math.min(...xs)
  const maxX = Math.max(...xs)
  const minY = Math.min(...ys)
  const maxY = Math.max(...ys)

  const scale = Math.min(
    (width - 2 * padding) / Math.max(maxX - minX, 1),
    (height - 2 * padding) / Math.max(maxY - minY, 1)
  )

  function project(point: [number, number]) {
    return {
      x: (width - (maxX - minX) * scale) / 2
        + (point[0] - minX) * scale,
      y: (height + (maxY - minY) * scale) / 2
        - (point[1] - minY) * scale,
    }
  }

  const positions = network.nodes.map(project)
  const hazard = project(network.center)

  const intensity = frame?.intensity ?? 0

  return (
    <div className="synthetic-network">

      <div className="map-header">
        <strong>
          Dinamik Ağ {frame ? `— T${frame.step}` : ''}
        </strong>
        <span className="muted">
          {network.nodes.length} düğüm ·
          {' '}{network.edges.length} kenar
        </span>
      </div>

      <svg
        viewBox={`0 0 ${width} ${height}`}
        className="network-svg"
        role="group"
        aria-label="Sentetik optimizasyon ağı"
      >

        {intensity > 0 && (
          <g pointerEvents="none">
            {[1, 0.65, 0.3].map(factor => (
              <circle
                key={factor}
                cx={hazard.x}
                cy={hazard.y}
                r={network.radius * scale * factor}
                fill="#ef4444"
                fillOpacity={0.14 * intensity}
                stroke="#ef4444"
                strokeOpacity={0.4}
                strokeDasharray="6 4"
              />
            ))}
          </g>
        )}

        {network.edges.map(([u, v], index) => (
          <line
            key={index}
            x1={positions[u].x}
            y1={positions[u].y}
            x2={positions[v].x}
            y2={positions[v].y}
            stroke={riskColor(frame?.risks[index] ?? 0)}
            strokeWidth={1.5}
          />
        ))}

        {frame?.selected_edges.map(index => {
          const [u, v] = network.edges[index]

          return (
            <line
              key={`solution-${index}`}
              x1={positions[u].x}
              y1={positions[u].y}
              x2={positions[v].x}
              y2={positions[v].y}
              stroke="#2dd4bf"
              strokeWidth={5}
              strokeLinecap="round"
              pointerEvents="none"
            />
          )
        })}

        {positions.map((point, index) => (
          <g
            key={index}
            className="interactive-node"
            onClick={() => onSelect(index)}
            onKeyDown={event => {
              if (
                event.key === 'Enter' ||
                event.key === ' '
              ) {
                event.preventDefault()
                onSelect(index)
              }
            }}
            tabIndex={0}
            role="button"
            aria-label={`Düğüm ${index}`}
          >

            <circle
              cx={point.x}
              cy={point.y}
              r={10}
              fill="transparent"
            />

            <circle
              cx={point.x}
              cy={point.y}
              r={
                index === source || index === target
                  ? 7 : 3
              }
              fill={
                index === source ? '#22c55e'
                : index === target ? '#3b82f6'
                : '#94a3b8'
              }
              stroke={
                index === source || index === target
                  ? '#ffffff' : 'none'
              }
              strokeWidth={2}
            />

            <title>Düğüm {index}</title>

            {(index === source || index === target) && (
              <text
                x={point.x}
                y={point.y - 12}
                fill="#ffffff"
                fontSize={14}
                textAnchor="middle"
              >
                {index === source ? 'A' : 'B'}
              </text>
            )}

          </g>
        ))}

      </svg>

      <div className="network-legend">
        {[
          ['#475569', 'Normal'],
          ['#eab308', 'Düşük Risk'],
          ['#f97316', 'Orta Risk'],
          ['#ef4444', 'Yüksek Risk'],
          ['#991b1b', 'Kritik Risk'],
          ['#2dd4bf', 'Model Çözümü'],
          ['#22c55e', 'Başlangıç'],
          ['#3b82f6', 'Hedef'],
        ].map(([color, label]) => (
          <span key={label}>
            <i style={{ backgroundColor: color }} />
            {label}
          </span>
        ))}
      </div>

    </div>
  )
}
