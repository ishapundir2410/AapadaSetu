import { motion } from "framer-motion";
import { PhoneCall, ExternalLink, Wifi } from "lucide-react";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { mockEvacuationRoutes, mockSafetyGuidelines } from "@/services/mockData";
import { Droplets, Zap, Wind, Waves } from "lucide-react";

const GUIDELINE_ICONS: Record<string, React.ReactNode> = {
  Flood: <Droplets className="h-6 w-6 text-blue-400" />,
  Earthquake: <Zap className="h-6 w-6 text-yellow-400" />,
  Cyclone: <Wind className="h-6 w-6 text-purple-400" />,
  Tsunami: <Waves className="h-6 w-6 text-red-400" />,
};

export default function EmergencyKit() {
  return (
    <div className="p-4 md:p-6 space-y-6 max-w-7xl mx-auto">
      {/* Offline Header */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <h2 className="text-2xl md:text-3xl font-bold tracking-tight">Emergency Kit</h2>
          <p className="text-muted-foreground mt-1">Contacts, hospitals, evacuation routes — available offline</p>
        </div>
        <div className="flex items-center gap-2 bg-green-500/10 border border-green-500/30 text-green-400 px-4 py-2 rounded-full text-sm font-medium">
          <Wifi className="h-4 w-4" />
          Works Offline
        </div>
      </div>

      {/* Emergency Numbers */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
        {[
          { number: "112", label: "National Emergency", color: "bg-red-500/10 border-red-500/30 text-red-400" },
          { number: "108", label: "Ambulance", color: "bg-orange-500/10 border-orange-500/30 text-orange-400" },
          { number: "101", label: "Fire Services", color: "bg-yellow-500/10 border-yellow-500/30 text-yellow-400" },
          { number: "1078", label: "Flood Control", color: "bg-blue-500/10 border-blue-500/30 text-blue-400" },
        ].map((c) => (
          <motion.div
            key={c.number}
            whileHover={{ scale: 1.03 }}
            className={`p-4 rounded-xl border ${c.color} text-center cursor-pointer transition-all`}
          >
            <PhoneCall className="h-6 w-6 mx-auto mb-2 opacity-80" />
            <p className="text-3xl font-black">{c.number}</p>
            <p className="text-xs mt-1 font-medium opacity-80">{c.label}</p>
          </motion.div>
        ))}
      </div>

      <Tabs defaultValue="guidelines">
        <TabsList className="grid w-full grid-cols-2 max-w-sm">
          <TabsTrigger value="guidelines">Safety Guidelines</TabsTrigger>
          <TabsTrigger value="routes">Evacuation Routes</TabsTrigger>
        </TabsList>

        {/* Evacuation Routes */}
        <TabsContent value="routes" className="mt-4 space-y-3">
          {mockEvacuationRoutes.map((r, i) => (
            <motion.div key={r.id} initial={{ opacity: 0, x: -10 }} animate={{ opacity: 1, x: 0 }} transition={{ delay: i * 0.06 }}>
              <Card className={`border-l-4 ${r.status === "Safe" ? "border-l-green-500 bg-green-500/5" : "border-l-yellow-500 bg-yellow-500/5"}`}>
                <CardContent className="pt-4 pb-4 flex items-center gap-4">
                  <div className="flex-1">
                    <p className="font-semibold text-sm">{r.name}</p>
                    <div className="flex items-center gap-3 mt-1 text-xs text-muted-foreground">
                      <span>📏 {r.distance}</span>
                      <span>⏱ {r.time}</span>
                      <span>🚶 {r.mode}</span>
                    </div>
                  </div>
                  <Badge variant={r.status === "Safe" ? "default" : "secondary"} className={r.status === "Safe" ? "bg-green-500/20 text-green-400 border-green-500/30" : ""}>
                    {r.status}
                  </Badge>
                  <button className="text-primary hover:text-primary/80 transition-colors">
                    <ExternalLink className="h-4 w-4" />
                  </button>
                </CardContent>
              </Card>
            </motion.div>
          ))}
        </TabsContent>

        {/* Safety Guidelines */}
        <TabsContent value="guidelines" className="mt-4">
          <div className="grid gap-4 md:grid-cols-2">
            {mockSafetyGuidelines.map((g, i) => (
              <motion.div key={g.disaster} initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: i * 0.08 }}>
                <Card>
                  <CardHeader className="pb-3">
                    <CardTitle className="flex items-center gap-3">
                      {GUIDELINE_ICONS[g.disaster]}
                      {g.disaster} Safety
                    </CardTitle>
                  </CardHeader>
                  <CardContent className="grid grid-cols-2 gap-4">
                    <div>
                      <p className="text-xs font-bold text-green-400 uppercase tracking-wider mb-2">✅ Do</p>
                      <ul className="space-y-1.5">
                        {g.dos.map((d) => (
                          <li key={d} className="text-xs text-muted-foreground flex items-start gap-1.5">
                            <span className="text-green-400 shrink-0 mt-0.5">•</span> {d}
                          </li>
                        ))}
                      </ul>
                    </div>
                    <div>
                      <p className="text-xs font-bold text-red-400 uppercase tracking-wider mb-2">❌ Don't</p>
                      <ul className="space-y-1.5">
                        {g.donts.map((d) => (
                          <li key={d} className="text-xs text-muted-foreground flex items-start gap-1.5">
                            <span className="text-red-400 shrink-0 mt-0.5">•</span> {d}
                          </li>
                        ))}
                      </ul>
                    </div>
                  </CardContent>
                </Card>
              </motion.div>
            ))}
          </div>
        </TabsContent>
      </Tabs>
    </div>
  );
}
