import { MapContainer, TileLayer, Circle, Popup, Marker, Tooltip } from "react-leaflet";
import L from "leaflet";
import "leaflet/dist/leaflet.css";

import { Badge } from "@/components/ui/badge";
import { mockHospitals, mockReliefCamps } from "@/services/mockData";

// Fix default Leaflet marker icons
delete (L.Icon.Default.prototype as unknown as Record<string, unknown>)._getIconUrl;
L.Icon.Default.mergeOptions({
  iconRetinaUrl: "https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.7.1/images/marker-icon-2x.png",
  iconUrl: "https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.7.1/images/marker-icon.png",
  shadowUrl: "https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.7.1/images/marker-shadow.png",
});

const disasterZones = [
  { id: "dz1", lat: 20.25, lng: 85.8, radius: 80000, color: "#8b5cf6", fillColor: "#8b5cf6", type: "Cyclone", region: "Odisha Coast", severity: "Critical" },
  { id: "dz2", lat: 26.2, lng: 91.7, radius: 120000, color: "#3b82f6", fillColor: "#3b82f6", type: "Flood", region: "Assam Valley", severity: "Critical" },
  { id: "dz3", lat: 19.07, lng: 72.87, radius: 60000, color: "#06b6d4", fillColor: "#06b6d4", type: "Heavy Rainfall", region: "Mumbai Metro", severity: "High" },
  { id: "dz4", lat: 25.6, lng: 85.1, radius: 90000, color: "#3b82f6", fillColor: "#3b82f6", type: "Flood", region: "Bihar Plains", severity: "High" },
  { id: "dz5", lat: 33.72, lng: 74.86, radius: 50000, color: "#f59e0b", fillColor: "#f59e0b", type: "Earthquake", region: "Reasi, J&K", severity: "Medium" },
  { id: "dz6", lat: 11.6, lng: 92.7, radius: 70000, color: "#ef4444", fillColor: "#ef4444", type: "Tsunami Watch", region: "Andaman Islands", severity: "Medium" },
];

export default function DisasterMap() {
  return (
    <div className="space-y-4 h-full flex flex-col">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-3xl font-bold tracking-tight">Live Disaster Map</h2>
          <p className="text-muted-foreground mt-1">Real-time geospatial intelligence — All active disaster zones overlaid</p>
        </div>
        <Badge variant="destructive" className="animate-pulse">LIVE</Badge>
      </div>

      {/* Legend */}
      <div className="flex flex-wrap gap-3 text-xs">
        {[
          { color: "#8b5cf6", label: "Cyclone Zone" },
          { color: "#3b82f6", label: "Flood Zone" },
          { color: "#f59e0b", label: "Earthquake Zone" },
          { color: "#06b6d4", label: "Heavy Rainfall" },
          { color: "#ef4444", label: "Tsunami Risk" },
          { color: "#22c55e", label: "Relief Camp" },
          { color: "#e11d48", label: "Hospital" },
        ].map((l) => (
          <div key={l.label} className="flex items-center gap-1.5 bg-secondary/40 px-2.5 py-1 rounded-full">
            <span className="h-3 w-3 rounded-full border-2" style={{ backgroundColor: l.color, borderColor: l.color }} />
            <span className="text-muted-foreground font-medium">{l.label}</span>
          </div>
        ))}
      </div>

      <div className="flex-1 rounded-xl overflow-hidden border border-border min-h-[500px]">
        <MapContainer
          center={[22.5, 82.5]}
          zoom={5}
          style={{ height: "100%", width: "100%", minHeight: 500, background: "#0f172a" }}
          className="z-0"
        >
          <TileLayer
            attribution='&copy; <a href="https://stadiamaps.com/">Stadia Maps</a>'
            url="https://tiles.stadiamaps.com/tiles/alidade_smooth_dark/{z}/{x}/{y}{r}.png"
          />

          {/* Disaster Zone Circles */}
          {disasterZones.map((zone) => (
            <Circle
              key={zone.id}
              center={[zone.lat, zone.lng]}
              radius={zone.radius}
              pathOptions={{ color: zone.color, fillColor: zone.fillColor, fillOpacity: 0.18, weight: 2, dashArray: "6 4" }}
            >
              <Popup>
                <div className="text-black font-medium">
                  <p className="font-bold">{zone.type}</p>
                  <p>{zone.region}</p>
                  <p className="text-red-600 font-semibold">{zone.severity}</p>
                </div>
              </Popup>
              <Tooltip direction="top" opacity={0.95}>
                <span className="font-semibold">{zone.type} — {zone.region}</span>
              </Tooltip>
            </Circle>
          ))}

          {/* Hospital Markers */}
          {mockHospitals.map((h) => (
            <Marker key={h.id} position={[h.lat, h.lng]}>
              <Popup>
                <div className="font-medium">
                  <p className="font-bold text-red-700">🏥 {h.name}</p>
                  <p>Available Beds: <strong>{h.available}</strong></p>
                  <p>📞 {h.contact}</p>
                </div>
              </Popup>
              <Tooltip>🏥 {h.name}</Tooltip>
            </Marker>
          ))}

          {/* Relief Camp Markers */}
          {mockReliefCamps.map((c) => (
            <Marker key={c.id} position={[c.lat, c.lng]}>
              <Popup>
                <div className="font-medium">
                  <p className="font-bold text-green-700">⛺ {c.name}</p>
                  <p>Capacity: {c.capacity} | Occupied: {c.occupied}</p>
                  <p>📞 {c.contact}</p>
                </div>
              </Popup>
              <Tooltip>⛺ {c.name}</Tooltip>
            </Marker>
          ))}
        </MapContainer>
      </div>
    </div>
  );
}
