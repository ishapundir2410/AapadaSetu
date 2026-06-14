import { useState } from "react";
import { motion } from "framer-motion";
import { FileText, Download, Plus, Eye, Filter, Loader2 } from "lucide-react";
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { mockReports } from "@/services/mockData";

const TYPE_COLORS: Record<string, string> = {
  Disaster: "bg-red-500/10 text-red-400 border-red-500/30",
  Resource: "bg-blue-500/10 text-blue-400 border-blue-500/30",
  Risk: "bg-orange-500/10 text-orange-400 border-orange-500/30",
};

export default function Reports() {
  const [generating, setGenerating] = useState(false);
  const [reports, setReports] = useState(mockReports);
  const [filter, setFilter] = useState("All");

  const generate = () => {
    setGenerating(true);
    setTimeout(() => {
      const newReport = {
        id: `r${Date.now()}`,
        title: `Auto-Generated Situation Report — ${new Date().toLocaleDateString("en-IN")}`,
        type: "Disaster",
        disaster: "All",
        date: new Date().toISOString().slice(0, 10),
        status: "Final",
        size: `${(Math.random() * 3 + 0.5).toFixed(1)} MB`,
      };
      setReports((prev) => [newReport, ...prev]);
      setGenerating(false);
    }, 2500);
  };

  const filtered = filter === "All" ? reports : reports.filter((r) => r.type === filter);

  return (
    <div className="space-y-6">
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <h2 className="text-3xl font-bold tracking-tight">Reports</h2>
          <p className="text-muted-foreground mt-1">Disaster situation reports, resource audits, and risk assessments</p>
        </div>
        <Button onClick={generate} disabled={generating} className="gap-2">
          {generating ? <Loader2 className="h-4 w-4 animate-spin" /> : <Plus className="h-4 w-4" />}
          {generating ? "Generating..." : "Generate New Report"}
        </Button>
      </div>

      {/* Stats */}
      <div className="grid grid-cols-3 gap-4">
        {["Disaster", "Resource", "Risk"].map((type) => (
          <Card key={type} className="text-center">
            <CardContent className="pt-5 pb-4">
              <p className="text-2xl font-bold">{reports.filter((r) => r.type === type).length}</p>
              <p className="text-xs text-muted-foreground">{type} Reports</p>
            </CardContent>
          </Card>
        ))}
      </div>

      {/* Filter */}
      <div className="flex items-center gap-2">
        <Filter className="h-4 w-4 text-muted-foreground" />
        {["All", "Disaster", "Resource", "Risk"].map((f) => (
          <button
            key={f}
            onClick={() => setFilter(f)}
            className={`px-3 py-1 rounded-full text-xs font-semibold border transition-all ${filter === f ? "bg-primary text-primary-foreground border-primary" : "border-border text-muted-foreground hover:border-primary/50"}`}
          >
            {f}
          </button>
        ))}
      </div>

      {/* Report List */}
      <Card>
        <CardHeader>
          <CardTitle>All Reports</CardTitle>
          <CardDescription>Click to view or download any report.</CardDescription>
        </CardHeader>
        <CardContent className="space-y-3">
          {filtered.map((r, i) => (
            <motion.div
              key={r.id}
              initial={{ opacity: 0, y: 8 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: i * 0.05 }}
              className="flex items-center gap-4 p-4 rounded-xl bg-secondary/30 hover:bg-secondary/50 transition-colors group"
            >
              <div className="p-2.5 rounded-lg bg-primary/10 text-primary">
                <FileText className="h-5 w-5" />
              </div>
              <div className="flex-1 min-w-0">
                <p className="font-semibold text-sm truncate">{r.title}</p>
                <div className="flex items-center gap-2 mt-1">
                  <span className={`text-[10px] font-medium px-2 py-0.5 rounded-full border ${TYPE_COLORS[r.type]}`}>{r.type}</span>
                  <span className="text-xs text-muted-foreground">{r.disaster}</span>
                  <span className="text-xs text-muted-foreground">·</span>
                  <span className="text-xs text-muted-foreground">{r.date}</span>
                  <span className="text-xs text-muted-foreground">·</span>
                  <span className="text-xs text-muted-foreground">{r.size}</span>
                </div>
              </div>
              <Badge variant={r.status === "Final" ? "default" : "secondary"} className="shrink-0">{r.status}</Badge>
              <div className="flex items-center gap-2 opacity-0 group-hover:opacity-100 transition-opacity">
                <Button variant="ghost" size="icon" className="h-8 w-8">
                  <Eye className="h-4 w-4" />
                </Button>
                <Button variant="ghost" size="icon" className="h-8 w-8">
                  <Download className="h-4 w-4" />
                </Button>
              </div>
            </motion.div>
          ))}
        </CardContent>
      </Card>
    </div>
  );
}
