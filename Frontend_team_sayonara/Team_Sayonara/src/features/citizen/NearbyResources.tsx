import { useState } from "react";
import { motion } from "framer-motion";
import { MapContainer, TileLayer, Marker, Popup, Tooltip } from "react-leaflet";
import L from "leaflet";
import "leaflet/dist/leaflet.css";
import { Hospital, Tent, MapPin, PhoneCall } from "lucide-react";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { mockHospitals, mockReliefCamps } from "@/services/mockData";

// Fix Leaflet icons
delete (L.Icon.Default.prototype as unknown as Record<string, unknown>)._getIconUrl;
L.Icon.Default.mergeOptions({
  iconRetinaUrl: "https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.7.1/images/marker-icon-2x.png",
  iconUrl: "https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.7.1/images/marker-icon.png",
  shadowUrl: "https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.7.1/images/marker-shadow.png",
});

const userLocation: [number, number] = [19.042, 72.855]; // Dharavi

export default function NearbyResources() {
  const [activeTab, setActiveTab] = useState("hospitals");

  return (
    <div className="p-4 md:p-6 space-y-6 max-w-7xl mx-auto h-full flex flex-col min-h-screen">
      <div>
        <h2 className="text-2xl md:text-3xl font-bold tracking-tight">Nearby Resources</h2>
        <p className="text-muted-foreground mt-1">Find critical infrastructure and relief shelters near you</p>
      </div>

      <div className="grid md:grid-cols-2 gap-6 flex-1 min-h-0">
        {/* List View */}
        <div className="flex flex-col h-full space-y-4">
          <Tabs value={activeTab} onValueChange={setActiveTab} className="flex-1 flex flex-col">
            <TabsList className="grid w-full grid-cols-2">
              <TabsTrigger value="hospitals">Hospitals</TabsTrigger>
              <TabsTrigger value="camps">Relief Camps</TabsTrigger>
            </TabsList>

            <TabsContent value="hospitals" className="flex-1 overflow-y-auto mt-4 space-y-3 pr-2">
              {mockHospitals.map((h, i) => (
                <motion.div key={h.id} initial={{ opacity: 0, x: -10 }} animate={{ opacity: 1, x: 0 }} transition={{ delay: i * 0.05 }}>
                  <Card className="hover:border-primary/30 transition-colors">
                    <CardContent className="pt-4 pb-4 flex items-center gap-4">
                      <div className="p-3 rounded-lg bg-red-500/10 text-red-400 shrink-0">
                        <Hospital className="h-6 w-6" />
                      </div>
                      <div className="flex-1 min-w-0">
                        <p className="font-semibold text-sm truncate">{h.name}</p>
                        <p className="text-xs text-muted-foreground flex items-center gap-1 mt-1">
                          <MapPin className="h-3 w-3 shrink-0" /> {h.district}
                        </p>
                      </div>
                      <div className="text-right shrink-0">
                        <p className="text-xs text-muted-foreground">Available Beds</p>
                        <p className={`font-bold text-lg ${h.available < 150 ? "text-red-400" : "text-green-400"}`}>{h.available}</p>
                      </div>
                      <a href={`tel:${h.contact}`} className="shrink-0 p-2 text-primary hover:bg-primary/10 rounded-full transition-colors">
                        <PhoneCall className="h-5 w-5" />
                      </a>
                    </CardContent>
                  </Card>
                </motion.div>
              ))}
            </TabsContent>

            <TabsContent value="camps" className="flex-1 overflow-y-auto mt-4 space-y-3 pr-2">
              {mockReliefCamps.map((c, i) => {
                const free = c.capacity - c.occupied;
                return (
                  <motion.div key={c.id} initial={{ opacity: 0, x: -10 }} animate={{ opacity: 1, x: 0 }} transition={{ delay: i * 0.05 }}>
                    <Card className="hover:border-primary/30 transition-colors">
                      <CardContent className="pt-4 pb-4 flex items-center gap-4">
                        <div className="p-3 rounded-lg bg-green-500/10 text-green-400 shrink-0">
                          <Tent className="h-6 w-6" />
                        </div>
                        <div className="flex-1 min-w-0">
                          <p className="font-semibold text-sm truncate">{c.name}</p>
                          <p className="text-xs text-muted-foreground flex items-center gap-1 mt-1">
                            <MapPin className="h-3 w-3 shrink-0" /> {c.district}
                          </p>
                        </div>
                        <div className="text-right shrink-0">
                          <p className="text-xs text-muted-foreground">Free Capacity</p>
                          <p className={`font-bold text-lg ${free < 100 ? "text-red-400" : "text-green-400"}`}>{free}</p>
                        </div>
                        <a href={`tel:${c.contact}`} className="shrink-0 p-2 text-primary hover:bg-primary/10 rounded-full transition-colors">
                          <PhoneCall className="h-5 w-5" />
                        </a>
                      </CardContent>
                    </Card>
                  </motion.div>
                );
              })}
            </TabsContent>
          </Tabs>
        </div>

        {/* Map View */}
        <Card className="h-[400px] md:h-full flex flex-col overflow-hidden">
          <CardHeader className="pb-3 shrink-0">
            <div className="flex items-center justify-between">
              <CardTitle className="text-base">Resource Map</CardTitle>
              <div className="flex gap-3 text-xs">
                <span className="flex items-center gap-1.5"><span className="h-2.5 w-2.5 rounded-full bg-blue-500 inline-block" />You</span>
                <span className="flex items-center gap-1.5"><span className="h-2.5 w-2.5 rounded-full bg-red-500 inline-block" />Hospital</span>
                <span className="flex items-center gap-1.5"><span className="h-2.5 w-2.5 rounded-full bg-green-500 inline-block" />Camp</span>
              </div>
            </div>
          </CardHeader>
          <CardContent className="p-0 flex-1">
            <MapContainer
              center={[19.07, 72.85]}
              zoom={11}
              style={{ height: "100%", width: "100%", minHeight: 300 }}
              className="z-0"
            >
              <TileLayer
                attribution='&copy; Stadia Maps'
                url="https://tiles.stadiamaps.com/tiles/alidade_smooth_dark/{z}/{x}/{y}{r}.png"
              />

              {/* User Location */}
              <Marker position={userLocation}>
                <Popup><strong>📍 Your Location</strong></Popup>
                <Tooltip permanent>📍 You</Tooltip>
              </Marker>

              {/* Hospitals */}
              {activeTab === "hospitals" && mockHospitals.map((h) => (
                <Marker key={h.id} position={[h.lat, h.lng]}>
                  <Popup>
                    <strong>🏥 {h.name}</strong><br />
                    Available Beds: {h.available}<br />
                    📞 {h.contact}
                  </Popup>
                  <Tooltip>🏥 {h.name}</Tooltip>
                </Marker>
              ))}

              {/* Camps */}
              {activeTab === "camps" && mockReliefCamps.map((c) => (
                <Marker key={c.id} position={[c.lat, c.lng]}>
                  <Popup>
                    <strong>⛺ {c.name}</strong><br />
                    Free Capacity: {c.capacity - c.occupied}<br />
                    📞 {c.contact}
                  </Popup>
                  <Tooltip>⛺ {c.name}</Tooltip>
                </Marker>
              ))}
            </MapContainer>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
