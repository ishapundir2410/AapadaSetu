import { motion } from "framer-motion";
import { AlertTriangle, MapPin, Navigation, PhoneCall, Hospital, Tent, Shield, Bell, ChevronRight } from "lucide-react";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Link } from "react-router-dom";
import { mockAlerts, mockHospitals, mockReliefCamps } from "@/services/mockData";

const ALERT_BG: Record<string, string> = {
  Critical: "border-l-red-500 bg-red-500/5",
  High: "border-l-orange-500 bg-orange-500/5",
  Medium: "border-l-yellow-500 bg-yellow-500/5",
};

export default function CitizenDashboard() {
  const nearbyHospital = mockHospitals[3];
  const nearbyCamp = mockReliefCamps[2];
  const localAlerts = mockAlerts.filter((a) => a.region.includes("Mumbai")).slice(0, 2);

  return (
    <div className="p-4 md:p-6 space-y-6 max-w-7xl mx-auto">
      {/* Header */}
      <motion.div initial={{ opacity: 0, y: -10 }} animate={{ opacity: 1, y: 0 }} className="flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <h2 className="text-2xl md:text-3xl font-bold tracking-tight">Stay Safe, Mumbai</h2>
          <p className="text-muted-foreground mt-1 flex items-center gap-1.5 text-sm">
            <MapPin className="h-4 w-4" /> Dharavi, Mumbai — Updated 2 min ago
          </p>
        </div>
        <Badge variant="destructive" className="w-fit px-3 py-1.5 text-sm animate-pulse gap-2">
          <AlertTriangle className="h-4 w-4" /> HIGH RISK AREA
        </Badge>
      </motion.div>

      {/* Quick Action Stat Cards */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        {[
          { title: "Current Risk", value: "HIGH", sub: "Heavy Rainfall", color: "text-orange-400 border-orange-500/30 bg-orange-500/5", icon: Shield, link: "/citizen/risk" },
          { title: "Safe Route", value: "Ready", sub: "2.4 km to camp", color: "text-green-400 border-green-500/30 bg-green-500/5", icon: Navigation, link: "/citizen/route" },
          { title: "Nearest Hospital", value: "KEM", sub: "420 beds free", color: "text-blue-400 border-blue-500/30 bg-blue-500/5", icon: Hospital, link: "/citizen/emergency" },
          { title: "Active Alerts", value: `${localAlerts.length}`, sub: "In your area", color: "text-red-400 border-red-500/30 bg-red-500/5", icon: Bell, link: "/citizen/emergency" },
        ].map((card, i) => (
          <motion.div key={card.title} initial={{ opacity: 0, y: 15 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: i * 0.08 }}>
            <Link to={card.link}>
              <Card className={`border ${card.color} hover:scale-[1.02] transition-transform cursor-pointer h-full`}>
                <CardContent className="pt-5 pb-4">
                  <div className="flex items-start justify-between">
                    <div>
                      <p className="text-xs text-muted-foreground uppercase tracking-widest">{card.title}</p>
                      <p className={`text-2xl font-black mt-1 ${card.color.split(" ")[0]}`}>{card.value}</p>
                      <p className="text-xs text-muted-foreground mt-1">{card.sub}</p>
                    </div>
                    <card.icon className={`h-8 w-8 opacity-60 ${card.color.split(" ")[0]}`} />
                  </div>
                </CardContent>
              </Card>
            </Link>
          </motion.div>
        ))}
      </div>

      {/* Main Content Grid */}
      <div className="grid gap-6 md:grid-cols-2">
        {/* Nearby Resources */}
        <Card>
          <CardHeader className="pb-3">
            <CardTitle className="text-base">Nearest Resources</CardTitle>
          </CardHeader>
          <CardContent className="space-y-3">
            <motion.div initial={{ opacity: 0, x: -10 }} animate={{ opacity: 1, x: 0 }} className="flex items-center gap-3 p-3 rounded-lg bg-red-500/5 border border-red-500/20">
              <div className="p-2 rounded-lg bg-red-500/10 text-red-400"><Hospital className="h-4 w-4" /></div>
              <div className="flex-1">
                <p className="font-semibold text-sm">{nearbyHospital.name}</p>
                <p className="text-xs text-muted-foreground">{nearbyHospital.available} beds • {nearbyHospital.contact}</p>
              </div>
              <ChevronRight className="h-4 w-4 text-muted-foreground" />
            </motion.div>
            <motion.div initial={{ opacity: 0, x: -10 }} animate={{ opacity: 1, x: 0 }} transition={{ delay: 0.1 }} className="flex items-center gap-3 p-3 rounded-lg bg-green-500/5 border border-green-500/20">
              <div className="p-2 rounded-lg bg-green-500/10 text-green-400"><Tent className="h-4 w-4" /></div>
              <div className="flex-1">
                <p className="font-semibold text-sm">{nearbyCamp.name}</p>
                <p className="text-xs text-muted-foreground">{nearbyCamp.capacity - nearbyCamp.occupied} free beds • {nearbyCamp.contact}</p>
              </div>
              <ChevronRight className="h-4 w-4 text-muted-foreground" />
            </motion.div>
            <Link to="/citizen/route">
              <Button className="w-full mt-2" size="sm">
                <Navigation className="h-4 w-4 mr-2" /> Find Safe Route
              </Button>
            </Link>
          </CardContent>
        </Card>

        {/* Local Alerts */}
        <Card>
          <CardHeader className="pb-3 flex flex-row items-center justify-between">
            <CardTitle className="text-base flex items-center gap-2">
              <Bell className="h-4 w-4 text-destructive animate-pulse" /> Local Alerts
            </CardTitle>
            <Badge variant="destructive">{localAlerts.length} Active</Badge>
          </CardHeader>
          <CardContent className="space-y-3">
            {localAlerts.map((a, i) => (
              <motion.div key={a.id} initial={{ opacity: 0, x: 10 }} animate={{ opacity: 1, x: 0 }} transition={{ delay: i * 0.1 }} className={`p-3 rounded-lg border-l-4 ${ALERT_BG[a.level]}`}>
                <div className="flex items-center gap-2 mb-1">
                  <span className="text-xs font-bold">{a.type}</span>
                  <Badge variant={a.level === "Critical" ? "destructive" : "outline"} className="text-[10px] py-0 h-4">{a.level}</Badge>
                </div>
                <p className="text-xs text-muted-foreground">{a.message}</p>
              </motion.div>
            ))}
            <p className="text-xs text-muted-foreground text-center pt-1">Keep emergency number <strong>112</strong> handy</p>
          </CardContent>
        </Card>
      </div>

      {/* Emergency Numbers Strip */}
      <Card className="bg-destructive/5 border-destructive/20">
        <CardContent className="pt-4 pb-4">
          <div className="flex flex-wrap items-center gap-4 md:gap-8 justify-center md:justify-start">
            <span className="text-sm font-semibold text-muted-foreground">Emergency Numbers:</span>
            {[{ n: "112", l: "Emergency" }, { n: "108", l: "Ambulance" }, { n: "101", l: "Fire" }, { n: "1078", l: "Flood" }].map((e) => (
              <a key={e.n} href={`tel:${e.n}`} className="flex items-center gap-2 text-sm font-bold text-foreground hover:text-primary transition-colors">
                <PhoneCall className="h-4 w-4 text-red-400" />
                <span>{e.n}</span>
                <span className="text-muted-foreground font-normal text-xs">{e.l}</span>
              </a>
            ))}
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
