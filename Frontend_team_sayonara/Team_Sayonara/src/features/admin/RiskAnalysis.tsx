import { useState } from "react";
import { motion } from "framer-motion";
import { ShieldAlert, TrendingUp, TrendingDown, Minus, Filter } from "lucide-react";
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { RadarChart, PolarGrid, PolarAngleAxis, Radar, ResponsiveContainer, ScatterChart, Scatter, XAxis, YAxis, CartesianGrid, Tooltip, ZAxis } from "recharts";
import { mockRiskScores } from "@/services/mockData";
import { predictEarthquakeRisk } from "@/services/api";

const LEVEL_COLORS: Record<string, string> = {
  Critical: "text-red-400 border-red-500/50 bg-red-500/10",
  High: "text-orange-400 border-orange-500/50 bg-orange-500/10",
  Medium: "text-yellow-400 border-yellow-500/50 bg-yellow-500/10",
  Low: "text-green-400 border-green-500/50 bg-green-500/10",
};

const LEVEL_BAR: Record<string, string> = {
  Critical: "bg-red-500",
  High: "bg-orange-500",
  Medium: "bg-yellow-500",
  Low: "bg-emerald-500",
};

const radarData = [
  { metric: "Flood Risk", score: 82 },
  { metric: "Cyclone Risk", score: 90 },
  { metric: "Earthquake Risk", score: 55 },
  { metric: "Tsunami Risk", score: 48 },
  { metric: "Rainfall Risk", score: 75 },
  { metric: "Infrastructure", score: 62 },
];

const scatterData = mockRiskScores.map((r) => ({
  x: r.score,
  y: Math.floor(Math.random() * 50) + 30,
  z: Math.floor(Math.random() * 300) + 100,
  region: r.region,
  level: r.level,
}));

export default function RiskAnalysis() {
  const [filter, setFilter] = useState<string>("All");
  const [mlResult, setMlResult] = useState<any>(null);
  const [mlLoading, setMlLoading] = useState(false);

  const runEarthquakePrediction = async () => {
    setMlLoading(true);
    try {
      const result = await predictEarthquakeRisk(28.6, 77.2, 10, 6.5);
      setMlResult(result);
    } catch (e) {
      setMlResult({ error: "Prediction failed" });
    } finally {
      setMlLoading(false);
    }
  };
  const levels = ["All", "Critical", "High", "Medium", "Low"];
  const filtered = filter === "All" ? mockRiskScores : mockRiskScores.filter((r) => r.level === filter);

  return (
    <div className="space-y-6">
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <h2 className="text-3xl font-bold tracking-tight">Risk Analysis</h2>
          <p className="text-muted-foreground mt-1">AI-computed regional vulnerability scores and hazard mapping</p>
        </div>
        <div className="flex items-center gap-2">
          <Filter className="h-4 w-4 text-muted-foreground" />
          {levels.map((l) => (
            <button
              key={l}
              onClick={() => setFilter(l)}
              className={`px-3 py-1 rounded-full text-xs font-semibold border transition-all ${filter === l ? "bg-primary text-primary-foreground border-primary" : "border-border text-muted-foreground hover:border-primary/50"}`}
            >
              {l}
            </button>
          ))}
        </div>
      </div>

      {/* Summary Counts */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
        {["Critical", "High", "Medium", "Low"].map((level) => {
          const count = mockRiskScores.filter((r) => r.level === level).length;
          return (
            <Card key={level} className={`border ${LEVEL_COLORS[level]}`}>
              <CardContent className="pt-5 pb-4 flex items-center gap-4">
                <ShieldAlert className="h-8 w-8 opacity-70" />
                <div>
                  <p className="text-3xl font-bold">{count}</p>
                  <p className="text-xs font-medium">{level} Zones</p>
                </div>
              </CardContent>
            </Card>
          );
        })}
      </div>

      {/* Charts Row */}
      <div className="grid gap-6 md:grid-cols-2">
        {/* Radar */}
        <Card>
          <CardHeader>
            <CardTitle>Multi-Hazard Risk Profile</CardTitle>
            <CardDescription>Composite national risk across all disaster categories</CardDescription>
          </CardHeader>
          <CardContent>
            <ResponsiveContainer width="100%" height={260}>
              <RadarChart data={radarData}>
                <PolarGrid stroke="#1e293b" />
                <PolarAngleAxis dataKey="metric" tick={{ fill: "#64748b", fontSize: 11 }} />
                <Radar name="Risk Score" dataKey="score" stroke="#f97316" fill="#f97316" fillOpacity={0.25} strokeWidth={2} />
              </RadarChart>
            </ResponsiveContainer>
          </CardContent>
        </Card>

        {/* Scatter / Heatmap proxy */}
        <Card>
          <CardHeader>
            <CardTitle>Risk vs Population Density</CardTitle>
            <CardDescription>Bubble size = estimated affected population (thousands)</CardDescription>
          </CardHeader>
          <CardContent>
            <ResponsiveContainer width="100%" height={260}>
              <ScatterChart>
                <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                <XAxis type="number" dataKey="x" name="Risk Score" domain={[20, 100]} tick={{ fill: "#64748b", fontSize: 11 }} label={{ value: "Risk Score", position: "bottom", fill: "#64748b", fontSize: 11 }} />
                <YAxis type="number" dataKey="y" name="Pop Density" tick={{ fill: "#64748b", fontSize: 11 }} />
                <ZAxis type="number" dataKey="z" range={[40, 400]} />
                <Tooltip contentStyle={{ background: "#0f172a", border: "1px solid #1e293b", borderRadius: 8 }} cursor={{ stroke: "#475569" }} />
                <Scatter data={scatterData} fill="#ef4444" fillOpacity={0.6} />
              </ScatterChart>
            </ResponsiveContainer>
          </CardContent>
        </Card>
      </div>

       {/* Live ML Prediction */}
      <Card className="border-orange-500/30 bg-orange-500/5">
        <CardHeader>
          <CardTitle className="text-orange-400">Live AI Earthquake Risk Prediction</CardTitle>
          <CardDescription>Run real-time ML model on current seismic parameters</CardDescription>
        </CardHeader>
        <CardContent className="space-y-4">
          <button
            onClick={runEarthquakePrediction}
            disabled={mlLoading}
            className="px-6 py-2 bg-orange-500 hover:bg-orange-600 text-white rounded-lg font-semibold text-sm transition-all disabled:opacity-50"
          >
            {mlLoading ? "Running ML Model..." : "Run Earthquake Risk Prediction"}
          </button>
          {mlResult && !mlResult.error && (
            <div className="grid grid-cols-3 gap-4 mt-4">
              {[
  { label: "Status", value: mlResult.status },
  { label: "Predicted Severity", value: mlResult.predicted_severity },
  { label: "Confidence", value: `${Number(mlResult.confidence).toFixed(2)}%` },
  { label: "Magnitude", value: mlResult.magnitude },
  { label: "Depth (km)", value: mlResult.depth_km },
  { label: "Location", value: `${mlResult.location?.lat}°N, ${mlResult.location?.lon}°E` },
  { label: "Medium Risk %", value: `${Number(mlResult.probabilities?.Medium).toFixed(4)}%` },
  { label: "High Risk %", value: `${Number(mlResult.probabilities?.High).toFixed(4)}%` },
  { label: "Critical Risk %", value: `${Number(mlResult.probabilities?.Critical).toFixed(2)}%` },
].map(({ label, value }) => (
  <div key={label} className="bg-secondary/40 rounded-lg p-3">
    <p className="text-xs text-muted-foreground capitalize">{label}</p>
    <p className="text-lg font-bold text-orange-400 mt-1">{String(value)}</p>
  </div>
))}
            </div>
          )}
          {mlResult?.error && (
            <p className="text-red-400 text-sm">{mlResult.error}</p>
          )}
        </CardContent>
      </Card>

      {/* Risk Score Table */}
      <Card>
        <CardHeader>
          <CardTitle>Regional Risk Scores</CardTitle>
          <CardDescription>Sorted by AI-computed vulnerability index — updated every 15 minutes</CardDescription>
        </CardHeader>
        <CardContent>
          <div className="space-y-3">
            {filtered.map((r, i) => {
              const trend = i % 3 === 0 ? "up" : i % 3 === 1 ? "down" : "stable";
              return (
                <motion.div
                  key={r.region}
                  initial={{ opacity: 0, x: -10 }}
                  animate={{ opacity: 1, x: 0 }}
                  transition={{ delay: i * 0.04 }}
                  className="grid grid-cols-12 items-center gap-3 p-3 rounded-lg bg-secondary/30 hover:bg-secondary/50 transition-colors"
                >
                  <div className="col-span-1 text-muted-foreground font-mono text-xs">#{i + 1}</div>
                  <div className="col-span-3 min-w-0">
                    <p className="font-semibold text-sm truncate">{r.region}</p>
                    <p className="text-xs text-muted-foreground">{r.state}</p>
                  </div>
                  <div className="col-span-2">
                    <Badge variant="outline" className="text-[10px]">{r.type}</Badge>
                  </div>
                  <div className="col-span-4">
                    <div className="flex items-center gap-2">
                      <div className="flex-1 h-2 bg-secondary rounded-full overflow-hidden">
                        <motion.div
                          className={`h-full rounded-full ${LEVEL_BAR[r.level]}`}
                          initial={{ width: 0 }}
                          animate={{ width: `${r.score}%` }}
                          transition={{ duration: 0.6, delay: i * 0.04 }}
                        />
                      </div>
                      <span className="text-sm font-bold w-8">{r.score}</span>
                    </div>
                  </div>
                  <div className="col-span-1 flex justify-center">
                    {trend === "up" ? <TrendingUp className="h-4 w-4 text-red-400" /> : trend === "down" ? <TrendingDown className="h-4 w-4 text-green-400" /> : <Minus className="h-4 w-4 text-yellow-400" />}
                  </div>
                  <div className="col-span-1 text-right">
                    <span className={`text-xs font-bold px-2 py-0.5 rounded-full border ${LEVEL_COLORS[r.level]}`}>{r.level}</span>
                  </div>
                </motion.div>
              );
            })}
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
