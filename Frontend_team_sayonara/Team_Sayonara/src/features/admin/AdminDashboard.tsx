import { motion } from "framer-motion";
import { Waves, Zap, Wind, CloudRain, Activity, ShieldAlert, Users, Package, Bell, TrendingUp } from "lucide-react";
import {
  AreaChart, Area, BarChart, Bar, PieChart, Pie, Cell, ResponsiveContainer,
  XAxis, YAxis, CartesianGrid, Tooltip, Legend
} from "recharts";
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import {
  mockSummary, mockLiveFeed, mockDisasterTrendData,
  mockDisasterDistribution, mockPopulationImpactData, mockResourceUtilization
} from "@/services/mockData";
import { useEffect, useState } from "react";
import { getDashboard, getAlerts } from "@/services/api";

const DISASTER_ICON: Record<string, React.ReactNode> = {
  Flood: <Waves className="h-4 w-4" />,
  Earthquake: <Zap className="h-4 w-4" />,
  Cyclone: <Wind className="h-4 w-4" />,
  "Heavy Rainfall": <CloudRain className="h-4 w-4" />,
  Tsunami: <Waves className="h-4 w-4" />,
};

const SEVERITY_COLORS: Record<string, string> = {
  Critical: "border-l-red-500 bg-red-500/5",
  High: "border-l-orange-500 bg-orange-500/5",
  Medium: "border-l-yellow-500 bg-yellow-500/5",
  Low: "border-l-green-500 bg-green-500/5",
};

const SEVERITY_BADGE: Record<string, "destructive" | "secondary" | "outline" | "default"> = {
  Critical: "destructive",
  High: "secondary",
  Medium: "outline",
  Low: "default",
};
function useDashboardData() {
  const [summary, setSummary] = useState(mockSummary);
  const [liveFeed, setLiveFeed] = useState(mockLiveFeed);

  useEffect(() => {
    getDashboard()
      .then((data) => {
        if (data) {
          setSummary({
            activeDisasters: data.total_disasters ?? mockSummary.activeDisasters,
            highRiskRegions: data.high_risk_count ?? mockSummary.highRiskRegions,
            resourcesDeployed: data.resources_deployed ?? mockSummary.resourcesDeployed,
            activeAgents: data.active_agents ?? mockSummary.activeAgents,
            criticalAlerts: data.critical_alerts ?? mockSummary.criticalAlerts,
          });
        }
      })
      .catch(() => {}); // silently fall back to mock data

    getAlerts()
      .then((data) => {
        if (data && Array.isArray(data)) {
          setLiveFeed(data.map((a: any) => ({
            id: a.id,
            type: a.disaster_type ?? "Alert",
            region: a.location ?? "Unknown",
            severity: a.severity ?? "Medium",
            message: a.message ?? "",
            time: a.created_at ?? "just now",
          })));
        }
      })
      .catch(() => {});
  }, []);

  return { summary, liveFeed };
}

export default function AdminDashboard() {
  const { summary, liveFeed } = useDashboardData();

  const statCards = [
    { label: "Active Disasters", value: summary.activeDisasters, icon: Activity, color: "text-red-400", bg: "bg-red-400/10", delta: "+2 this hour" },
    { label: "High Risk Regions", value: summary.highRiskRegions, icon: ShieldAlert, color: "text-orange-400", bg: "bg-orange-400/10", delta: "5 states affected" },
    { label: "Affected Population", value: "12.4L", icon: Users, color: "text-yellow-400", bg: "bg-yellow-400/10", delta: "1.24M citizens" },
    { label: "Resources Deployed", value: summary.resourcesDeployed.toLocaleString(), icon: Package, color: "text-blue-400", bg: "bg-blue-400/10", delta: "Nationwide assets" },
    { label: "Active AI Agents", value: summary.activeAgents, icon: TrendingUp, color: "text-purple-400", bg: "bg-purple-400/10", delta: "Pipeline running" },
    { label: "Critical Alerts", value: summary.criticalAlerts, icon: Bell, color: "text-red-500", bg: "bg-red-500/10", delta: "Unacknowledged" },
  ];

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <h2 className="text-3xl font-bold tracking-tight">National Overview</h2>
          <p className="text-muted-foreground mt-1">Real-time disaster intelligence — All India Command View</p>
        </div>
        <div className="flex items-center space-x-3">
          <span className="relative flex h-3 w-3">
            <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-green-400 opacity-75"></span>
            <span className="relative inline-flex rounded-full h-3 w-3 bg-green-500"></span>
          </span>
          <span className="text-sm font-medium text-green-400">Live Feed Active</span>
        </div>
      </div>

      {/* Stats Grid */}
      <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3 xl:grid-cols-6">
        {statCards.map((card, i) => (
          <motion.div key={card.label} initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: i * 0.07 }}>
            <Card className="relative overflow-hidden border-border hover:border-primary/40 transition-colors">
              <div className={`absolute right-0 top-0 w-16 h-16 rounded-bl-3xl ${card.bg} flex items-center justify-center`}>
                <card.icon className={`h-6 w-6 ${card.color}`} />
              </div>
              <CardContent className="pt-6 pb-4">
                <p className="text-xs text-muted-foreground uppercase tracking-widest">{card.label}</p>
                <p className={`text-3xl font-bold mt-1 ${card.color}`}>{card.value}</p>
                <p className="text-xs text-muted-foreground mt-2">{card.delta}</p>
              </CardContent>
            </Card>
          </motion.div>
        ))}
      </div>

      {/* Charts Row 1 */}
      <div className="grid gap-6 md:grid-cols-5">
        {/* Disaster Trend */}
        <Card className="md:col-span-3">
          <CardHeader>
            <CardTitle>Disaster Frequency Trend</CardTitle>
            <CardDescription>Monthly disaster event count by category</CardDescription>
          </CardHeader>
          <CardContent>
            <ResponsiveContainer width="100%" height={240}>
              <AreaChart data={mockDisasterTrendData}>
                <defs>
                  <linearGradient id="flood" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#3b82f6" stopOpacity={0.3} />
                    <stop offset="95%" stopColor="#3b82f6" stopOpacity={0} />
                  </linearGradient>
                  <linearGradient id="cyclone" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#8b5cf6" stopOpacity={0.3} />
                    <stop offset="95%" stopColor="#8b5cf6" stopOpacity={0} />
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                <XAxis dataKey="month" tick={{ fill: "#64748b", fontSize: 12 }} />
                <YAxis tick={{ fill: "#64748b", fontSize: 12 }} />
                <Tooltip contentStyle={{ background: "#0f172a", border: "1px solid #1e293b", borderRadius: 8 }} />
                <Legend />
                <Area type="monotone" dataKey="Flood" stroke="#3b82f6" fill="url(#flood)" strokeWidth={2} />
                <Area type="monotone" dataKey="Cyclone" stroke="#8b5cf6" fill="url(#cyclone)" strokeWidth={2} />
                <Area type="monotone" dataKey="Earthquake" stroke="#f59e0b" fill="none" strokeWidth={2} strokeDasharray="4 2" />
                <Area type="monotone" dataKey="Rainfall" stroke="#06b6d4" fill="none" strokeWidth={2} />
              </AreaChart>
            </ResponsiveContainer>
          </CardContent>
        </Card>

        {/* Distribution Pie */}
        <Card className="md:col-span-2">
          <CardHeader>
            <CardTitle>Disaster Distribution</CardTitle>
            <CardDescription>Current active disaster breakdown</CardDescription>
          </CardHeader>
          <CardContent>
            <ResponsiveContainer width="100%" height={180}>
              <PieChart>
                <Pie data={mockDisasterDistribution} cx="50%" cy="50%" innerRadius={50} outerRadius={80} paddingAngle={4} dataKey="value">
                  {mockDisasterDistribution.map((entry, index) => (
                    <Cell key={`cell-${index}`} fill={entry.color} />
                  ))}
                </Pie>
                <Tooltip contentStyle={{ background: "#0f172a", border: "1px solid #1e293b", borderRadius: 8 }} />
              </PieChart>
            </ResponsiveContainer>
            <div className="space-y-2 mt-2">
              {mockDisasterDistribution.map((d) => (
                <div key={d.name} className="flex items-center justify-between text-sm">
                  <div className="flex items-center gap-2">
                    <span className="h-2 w-2 rounded-full" style={{ background: d.color }} />
                    <span className="text-muted-foreground">{d.name}</span>
                  </div>
                  <span className="font-semibold">{d.value}%</span>
                </div>
              ))}
            </div>
          </CardContent>
        </Card>
      </div>

      {/* Charts Row 2 */}
      <div className="grid gap-6 md:grid-cols-5">
        {/* Population Impact */}
        <Card className="md:col-span-2">
          <CardHeader>
            <CardTitle>Population Impact</CardTitle>
            <CardDescription>Affected vs. evacuated by state</CardDescription>
          </CardHeader>
          <CardContent>
            <ResponsiveContainer width="100%" height={220}>
              <BarChart data={mockPopulationImpactData} layout="vertical">
                <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" horizontal={false} />
                <XAxis type="number" tick={{ fill: "#64748b", fontSize: 11 }} tickFormatter={(v) => `${(v / 1000).toFixed(0)}k`} />
                <YAxis type="category" dataKey="state" tick={{ fill: "#64748b", fontSize: 11 }} width={70} />
                <Tooltip contentStyle={{ background: "#0f172a", border: "1px solid #1e293b", borderRadius: 8 }} formatter={(v) => typeof v === "number" ? v.toLocaleString() : String(v)} />
                <Bar dataKey="affected" fill="#ef4444" radius={[0, 4, 4, 0]} name="Affected" />
                <Bar dataKey="evacuated" fill="#22c55e" radius={[0, 4, 4, 0]} name="Evacuated" />
              </BarChart>
            </ResponsiveContainer>
          </CardContent>
        </Card>

        {/* Live Feed */}
        <Card className="md:col-span-3">
          <CardHeader className="flex flex-row items-center justify-between">
            <div>
              <CardTitle>Live Incident Feed</CardTitle>
              <CardDescription>Real-time events across all active zones</CardDescription>
            </div>
            <Badge variant="destructive" className="animate-pulse">LIVE</Badge>
          </CardHeader>
          <CardContent className="space-y-2 max-h-60 overflow-y-auto pr-2">
            {liveFeed.map((item, i) => (
              <motion.div
                key={item.id}
                initial={{ opacity: 0, x: -10 }}
                animate={{ opacity: 1, x: 0 }}
                transition={{ delay: i * 0.05 }}
                className={`flex items-start gap-3 p-3 rounded-lg border-l-4 ${SEVERITY_COLORS[item.severity]}`}
              >
                <div className="text-muted-foreground shrink-0">{DISASTER_ICON[item.type] ?? <Activity className="h-4 w-4" />}</div>
                <div className="min-w-0 flex-1">
                  <div className="flex items-center gap-2 mb-1">
                    <span className="text-xs font-bold text-foreground">{item.type}</span>
                    <span className="text-xs text-muted-foreground">·</span>
                    <span className="text-xs text-muted-foreground">{item.region}</span>
                    <Badge variant={SEVERITY_BADGE[item.severity]} className="ml-auto text-[10px] py-0 h-4">{item.severity}</Badge>
                  </div>
                  <p className="text-xs text-muted-foreground leading-relaxed">{item.message}</p>
                </div>
                <span className="text-[10px] text-muted-foreground shrink-0">{item.time}</span>
              </motion.div>
            ))}
          </CardContent>
        </Card>
      </div>

      {/* Resource Utilization */}
      <Card>
        <CardHeader>
          <CardTitle>Resource Utilization</CardTitle>
          <CardDescription>Deployment levels across all resource categories</CardDescription>
        </CardHeader>
        <CardContent>
          <div className="space-y-4">
            {mockResourceUtilization.map((r) => {
              const pct = Math.round((r.deployed / r.total) * 100);
              const barColor = pct >= 90 ? "bg-red-500" : pct >= 70 ? "bg-orange-500" : "bg-emerald-500";
              return (
                <div key={r.name} className="space-y-1">
                  <div className="flex justify-between text-sm">
                    <span className="font-medium">{r.name}</span>
                    <span className="text-muted-foreground">{r.deployed.toLocaleString()} / {r.total.toLocaleString()} ({pct}%)</span>
                  </div>
                  <div className="h-2 w-full bg-secondary rounded-full overflow-hidden">
                    <motion.div
                      className={`h-full rounded-full ${barColor}`}
                      initial={{ width: 0 }}
                      animate={{ width: `${pct}%` }}
                      transition={{ duration: 0.8, ease: "easeOut" }}
                    />
                  </div>
                </div>
              );
            })}
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
