import { motion } from "framer-motion";
import { AlertTriangle, Waves, Zap, Wind, CloudRain, TrendingUp, MapPin } from "lucide-react";
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { RadialBarChart, RadialBar, ResponsiveContainer, LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip } from "recharts";
import { mockRiskScores } from "@/services/mockData";

const userRisk = mockRiskScores.find((r) => r.region === "Mumbai Metro") ?? mockRiskScores[2];

const riskHistory = [
  { time: "6h ago", score: 42 },
  { time: "5h ago", score: 55 },
  { time: "4h ago", score: 61 },
  { time: "3h ago", score: 68 },
  { time: "2h ago", score: 72 },
  { time: "1h ago", score: 70 },
  { time: "Now", score: 74 },
];

const radialData = [{ name: "Risk", value: userRisk.score, fill: userRisk.level === "Critical" ? "#ef4444" : userRisk.level === "High" ? "#f97316" : "#eab308" }];

const LEVEL_COLOR: Record<string, string> = {
  Critical: "text-red-400",
  High: "text-orange-400",
  Medium: "text-yellow-400",
  Low: "text-green-400",
};

export default function MyAreaRisk() {
  return (
    <div className="p-4 md:p-6 space-y-6 max-w-7xl mx-auto">
      <div>
        <h2 className="text-2xl md:text-3xl font-bold tracking-tight">My Area Risk</h2>
        <p className="text-muted-foreground mt-1 flex items-center gap-1.5">
          <MapPin className="h-4 w-4" /> Mumbai Metropolitan Region
        </p>
      </div>

      <div className="grid gap-6 md:grid-cols-3">
        {/* Risk Gauge */}
        <Card className="flex flex-col items-center justify-center py-6">
          <CardHeader className="pb-2 text-center">
            <CardTitle>Current Risk Score</CardTitle>
            <CardDescription>AI computed vulnerability index</CardDescription>
          </CardHeader>
          <CardContent className="flex flex-col items-center">
            <div className="relative">
              <ResponsiveContainer width={180} height={180}>
                <RadialBarChart cx="50%" cy="50%" innerRadius={60} outerRadius={80} startAngle={90} endAngle={-270} data={radialData}>
                  <RadialBar dataKey="value" cornerRadius={8} background={{ fill: "#1e293b" }} />
                </RadialBarChart>
              </ResponsiveContainer>
              <div className="absolute inset-0 flex flex-col items-center justify-center">
                <span className={`text-5xl font-black ${LEVEL_COLOR[userRisk.level]}`}>{userRisk.score}</span>
                <span className={`text-sm font-bold ${LEVEL_COLOR[userRisk.level]}`}>{userRisk.level}</span>
              </div>
            </div>
            <Badge variant={userRisk.level === "Critical" ? "destructive" : "secondary"} className="mt-4 text-sm px-4 py-1">
              {userRisk.type} Threat
            </Badge>
          </CardContent>
        </Card>

        {/* Risk History */}
        <Card className="md:col-span-2">
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <TrendingUp className="h-4 w-4 text-orange-400" /> Risk Level Trend
            </CardTitle>
            <CardDescription>Your area's AI risk score over the past 6 hours</CardDescription>
          </CardHeader>
          <CardContent>
            <ResponsiveContainer width="100%" height={200}>
              <LineChart data={riskHistory}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                <XAxis dataKey="time" tick={{ fill: "#64748b", fontSize: 11 }} />
                <YAxis domain={[0, 100]} tick={{ fill: "#64748b", fontSize: 11 }} />
                <Tooltip contentStyle={{ background: "#0f172a", border: "1px solid #1e293b", borderRadius: 8 }} />
                <Line type="monotone" dataKey="score" stroke="#f97316" strokeWidth={2.5} dot={{ fill: "#f97316", r: 4 }} activeDot={{ r: 6 }} />
              </LineChart>
            </ResponsiveContainer>
          </CardContent>
        </Card>
      </div>

      {/* Nearby Hazard Breakdown */}
      <Card>
        <CardHeader>
          <CardTitle>Active Threats Near You</CardTitle>
          <CardDescription>All hazard types currently monitored in your area</CardDescription>
        </CardHeader>
        <CardContent>
          <div className="grid gap-3 md:grid-cols-2 lg:grid-cols-4">
            {[
              { type: "Heavy Rainfall", icon: CloudRain, level: "High", score: 74, desc: "140mm in 6 hrs — orange alert" },
              { type: "Flood Risk", icon: Waves, level: "Medium", score: 58, desc: "Coastal flooding possible in 12h" },
              { type: "Wind Speed", icon: Wind, level: "Low", score: 32, desc: "35 km/h gusts — non-critical" },
              { type: "Seismic Activity", icon: Zap, level: "Low", score: 18, desc: "No seismic events recorded" },
            ].map((h, i) => (
              <motion.div
                key={h.type}
                initial={{ opacity: 0, y: 10 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ delay: i * 0.08 }}
                className="p-4 rounded-xl bg-secondary/30 border border-border hover:border-primary/30 transition-colors"
              >
                <div className="flex items-center gap-3 mb-3">
                  <div className="p-2 rounded-lg bg-primary/10">
                    <h.icon className="h-4 w-4 text-primary" />
                  </div>
                  <span className="font-semibold text-sm">{h.type}</span>
                </div>
                <div className="flex items-end justify-between">
                  <div>
                    <span className={`text-2xl font-black ${LEVEL_COLOR[h.level]}`}>{h.score}</span>
                    <Badge variant={h.level === "High" ? "secondary" : "outline"} className="ml-2 text-[10px]">{h.level}</Badge>
                  </div>
                </div>
                <p className="text-xs text-muted-foreground mt-2">{h.desc}</p>
              </motion.div>
            ))}
          </div>
        </CardContent>
      </Card>

      {/* Safety Recommendation */}
      <Card className="border-orange-500/30 bg-orange-500/5">
        <CardContent className="pt-5 pb-5 flex items-start gap-4">
          <AlertTriangle className="h-8 w-8 text-orange-400 shrink-0 mt-1" />
          <div>
            <h3 className="font-bold text-lg text-orange-400">Safety Recommendation</h3>
            <p className="text-sm text-muted-foreground mt-1 leading-relaxed">
              Based on current risk levels, you are advised to <strong className="text-foreground">avoid low-lying areas and waterlogged streets</strong>. Ensure your emergency kit is ready and stay tuned to IMD updates. Your nearest relief camp (Andheri Sports Complex, 2.4 km) has capacity available.
            </p>
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
