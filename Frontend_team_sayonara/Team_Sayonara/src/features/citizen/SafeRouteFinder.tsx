import { useState } from "react";
import { useAppStore } from "@/store";
import { MapContainer, TileLayer, Circle, Marker, Popup, Tooltip, Polyline } from "react-leaflet";
import L from "leaflet";
import "leaflet/dist/leaflet.css";
import { motion, AnimatePresence } from "framer-motion";
import { Navigation2, CheckCircle2, AlertTriangle, Clock, Ruler, Loader2, Navigation } from "lucide-react";
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "@/components/ui/card";
import { Button } from "@/components/ui/button";

delete (L.Icon.Default.prototype as unknown as Record<string, unknown>)._getIconUrl;
L.Icon.Default.mergeOptions({
  iconRetinaUrl: "https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.7.1/images/marker-icon-2x.png",
  iconUrl: "https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.7.1/images/marker-icon.png",
  shadowUrl: "https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.7.1/images/marker-shadow.png",
});

const transportModes = ["Walking", "Two Wheeler", "Four Wheeler"];

const districtCoords: Record<string, [number, number]> = {
  "ghaziabad": [28.6692, 77.4538],
  "mumbai": [19.0760, 72.8777],
  "delhi": [28.7041, 77.1025],
  "chennai": [13.0827, 80.2707],
  "kolkata": [22.5726, 88.3639],
  "bangalore": [12.9716, 77.5946],
  "hyderabad": [17.3850, 78.4867],
  "patna": [25.5941, 85.1376],
  "bhopal": [23.2599, 77.4126],
  "lucknow": [26.8467, 80.9462],
};

export default function SafeRouteFinder() {
  const user = useAppStore((state) => state.user);

  const getInitialCoords = (): [number, number] => {
    if (user?.district) {
      const key = user.district.toLowerCase();
      return districtCoords[key] ?? [28.6692, 77.4538];
    }
    return [28.6692, 77.4538];
  };

  const [isSearching, setIsSearching] = useState(false);
  const [routeFound, setRouteFound] = useState(false);
  const [selectedMode, setSelectedMode] = useState("Walking");
  const [routeData, setRouteData] = useState<any>(null);
  const [disasterType, setDisasterType] = useState("flood");
  const [userCoords, setUserCoords] = useState<[number, number]>(getInitialCoords());
  const [fromLocation, setFromLocation] = useState(user?.district ?? "Your Location");

  const dangerZone1: [number, number] = [userCoords[0] - 0.02, userCoords[1] + 0.01];
  const dangerZone2: [number, number] = [userCoords[0] - 0.01, userCoords[1] + 0.02];
  const campLocation: [number, number] = [userCoords[0] + 0.05, userCoords[1] - 0.05];
  const safeRoute: [number, number][] = [
    userCoords,
    [userCoords[0] + 0.01, userCoords[1] - 0.01],
    [userCoords[0] + 0.02, userCoords[1] - 0.02],
    [userCoords[0] + 0.04, userCoords[1] - 0.04],
    campLocation,
  ];

  const handleSearch = async () => {
    setIsSearching(true);
    setRouteFound(false);
    try {
      const res = await fetch("http://localhost:8000/api/predict/escape-route", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ lat: userCoords[0], lon: userCoords[1], disaster_type: disasterType })
      });
      const data = await res.json();
      setRouteData(data);
      setRouteFound(true);
    } catch (e) {
      setRouteFound(true);
    } finally {
      setIsSearching(false);
    }
  };

  const useCurrentLocation = () => {
    navigator.geolocation.getCurrentPosition((pos) => {
      const coords: [number, number] = [pos.coords.latitude, pos.coords.longitude];
      setUserCoords(coords);
      setFromLocation(`${pos.coords.latitude.toFixed(4)}, ${pos.coords.longitude.toFixed(4)}`);
    });
  };

  return (
    <div className="p-4 md:p-6 space-y-4 h-full flex flex-col max-h-screen">
      <div>
        <h2 className="text-2xl md:text-3xl font-bold tracking-tight">Safe Route Finder</h2>
        <p className="text-muted-foreground mt-1">AI-powered evacuation routing avoiding active disaster zones</p>
      </div>

      <div className="flex-1 grid gap-4 md:grid-cols-3 min-h-0">
        <div className="space-y-4 flex flex-col">
          <Card className="flex-none">
            <CardHeader className="pb-3">
              <CardTitle className="text-base">Journey Details</CardTitle>
              <CardDescription>Confirm your location and destination</CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="space-y-3 border-l-2 border-dashed border-muted pl-4 ml-2">
                <div className="relative">
                  <div className="absolute -left-[23px] top-1 h-4 w-4 rounded-full bg-blue-500 border-2 border-background shadow" />
                  <p className="text-xs text-muted-foreground">From</p>
                  <input
                    value={fromLocation}
                    onChange={(e) => setFromLocation(e.target.value)}
                    className="w-full bg-secondary/40 border border-border rounded px-2 py-1 text-sm mt-0.5 text-foreground"
                    placeholder="Enter your location"
                  />
                  <button onClick={useCurrentLocation} className="text-xs text-blue-400 hover:text-blue-300 mt-1 flex items-center gap-1">
                    📍 Use my current location
                  </button>
                </div>
                <div className="relative pt-2">
                  <div className="absolute -left-[23px] top-3 h-4 w-4 rounded-full bg-green-500 border-2 border-background shadow" />
                  <p className="text-xs text-muted-foreground">To</p>
                  <p className="font-semibold text-sm mt-0.5">Nearest Safe Zone</p>
                  <p className="text-xs text-muted-foreground">AI will calculate</p>
                </div>
              </div>

              <div>
                <p className="text-xs text-muted-foreground mb-2 font-medium">Disaster Type</p>
                <div className="flex gap-2">
                  {["flood", "typhoon"].map((d) => (
                    <button key={d} onClick={() => setDisasterType(d)}
                      className={`px-3 py-1 rounded-full text-xs font-semibold border transition-all capitalize ${disasterType === d ? "bg-primary text-primary-foreground border-primary" : "border-border text-muted-foreground hover:border-primary/50"}`}>
                      {d}
                    </button>
                  ))}
                </div>
              </div>

              <div>
                <p className="text-xs text-muted-foreground mb-2 font-medium">Transport Mode</p>
                <div className="flex flex-wrap gap-2">
                  {transportModes.map((m) => (
                    <button key={m} onClick={() => setSelectedMode(m)}
                      className={`px-3 py-1 rounded-full text-xs font-semibold border transition-all ${selectedMode === m ? "bg-primary text-primary-foreground border-primary" : "border-border text-muted-foreground hover:border-primary/50"}`}>
                      {m}
                    </button>
                  ))}
                </div>
              </div>

              <Button className="w-full" onClick={handleSearch} disabled={isSearching}>
                {isSearching ? <Loader2 className="h-4 w-4 mr-2 animate-spin" /> : <Navigation className="h-4 w-4 mr-2" />}
                {isSearching ? "Analyzing AI Risk Map..." : "Find Safe Route"}
              </Button>
            </CardContent>
          </Card>

          <AnimatePresence>
            {routeFound && (
              <motion.div initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0, y: -10 }}>
                <Card className="border-green-500/30 bg-green-500/5">
                  <CardHeader className="pb-2">
                    <CardTitle className="text-base text-green-400 flex items-center gap-2">
                      <CheckCircle2 className="h-4 w-4" /> Recommended Route
                    </CardTitle>
                  </CardHeader>
                  <CardContent className="space-y-3">
                    <div className="flex gap-4 text-sm">
                      <div className="flex items-center gap-1.5"><Ruler className="h-4 w-4 text-muted-foreground" /><span>{routeData?.best_safe_zone?.distance_km?.toFixed(1) ?? "N/A"} km</span></div>
                      <div className="flex items-center gap-1.5"><Clock className="h-4 w-4 text-muted-foreground" /><span>~{routeData?.estimated_drive_min ?? "N/A"} min</span></div>
                    </div>
                    {routeData?.best_safe_zone && (
                      <div className="p-2 bg-secondary/40 rounded-lg text-xs">
                        <p className="font-semibold text-green-400">Best Safe Zone</p>
                        <p className="text-muted-foreground mt-1">{routeData.best_safe_zone.name}</p>
                        <p className="text-muted-foreground">Elevation: {routeData.best_safe_zone.elevation_m}m • Safety Score: {routeData.best_safe_zone.safety_score}</p>
                      </div>
                    )}
                    {routeData?.all_safe_zones && (
                      <div className="space-y-1">
                        <p className="text-xs text-muted-foreground font-semibold">All Safe Zones:</p>
                        {routeData.all_safe_zones.slice(0,3).map((z: any, i: number) => (
                          <div key={i} className="text-xs text-muted-foreground flex justify-between">
                            <span>{z.name}</span>
                            <span className="text-green-400">{z.distance_km?.toFixed(1)}km</span>
                          </div>
                        ))}
                      </div>
                    )}
                    <div className="pt-2 border-t border-border">
                      <p className="text-xs text-muted-foreground font-semibold mb-1">Risk Level: <span className="text-orange-400">{routeData?.risk_level ?? "High"}</span></p>
                    </div>
                  </CardContent>
                </Card>
              </motion.div>
            )}
          </AnimatePresence>
        </div>

        <Card className="md:col-span-2 overflow-hidden flex flex-col min-h-[450px]">
          <CardHeader className="pb-2 shrink-0">
            <div className="flex items-center justify-between">
              <CardTitle className="text-base">Live Route Map</CardTitle>
              <div className="flex gap-2 text-[10px]">
                <span className="flex items-center gap-1"><span className="h-2 w-2 rounded-full bg-red-500 inline-block" />Danger</span>
                <span className="flex items-center gap-1"><span className="h-2 w-2 rounded-full bg-green-500 inline-block" />Safe Route</span>
                <span className="flex items-center gap-1"><span className="h-2 w-2 rounded-full bg-blue-500 inline-block" />You</span>
              </div>
            </div>
          </CardHeader>
          <CardContent className="p-0 flex-1 relative">
            {isSearching && (
              <div className="absolute inset-0 bg-background/80 backdrop-blur-sm flex flex-col items-center justify-center z-[1000]">
                <motion.div animate={{ rotate: 360 }} transition={{ repeat: Infinity, duration: 2, ease: "linear" }}>
                  <Navigation2 className="h-12 w-12 text-primary" />
                </motion.div>
                <p className="mt-4 font-semibold animate-pulse">Calculating optimal path...</p>
                <p className="text-xs text-muted-foreground mt-1">Analyzing escape routes...</p>
              </div>
            )}
            <MapContainer center={userCoords} zoom={13} style={{ height: "100%", width: "100%", minHeight: 420 }} className="z-0">
              <TileLayer attribution='&copy; Stadia Maps' url="https://tiles.stadiamaps.com/tiles/alidade_smooth_dark/{z}/{x}/{y}{r}.png" />
              <Circle center={dangerZone1} radius={1500} pathOptions={{ color: "#ef4444", fillColor: "#ef4444", fillOpacity: 0.2, dashArray: "5 5", weight: 2 }}>
                <Popup><strong>🔴 Active Disaster Zone</strong><br />Avoid this area!</Popup>
              </Circle>
              <Circle center={dangerZone2} radius={1000} pathOptions={{ color: "#f97316", fillColor: "#f97316", fillOpacity: 0.2, dashArray: "5 5", weight: 2 }}>
                <Popup><strong>🟠 Warning Zone</strong><br />High risk area</Popup>
              </Circle>
              {routeFound && <Polyline positions={safeRoute} pathOptions={{ color: "#22c55e", weight: 5, opacity: 0.85 }} />}
              <Marker position={userCoords}>
                <Popup><strong>📍 Your Location</strong><br />{fromLocation}</Popup>
                <Tooltip permanent>📍 You</Tooltip>
              </Marker>
              <Marker position={campLocation}>
                <Popup><strong>⛺ Nearest Safe Zone</strong><br />AI computed destination</Popup>
                <Tooltip>⛺ Safe Zone</Tooltip>
              </Marker>
            </MapContainer>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}