import { useEffect, useState } from "react";
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { motion } from "framer-motion";
import { Satellite, CloudRain, Cpu, ShieldAlert, BarChart3, Truck, Route, FileText, ArrowRight } from "lucide-react";

export default function AgentMonitoring() {
  const [activeStep, setActiveStep] = useState(0);

  const agents = [
    { id: 1, name: "Satellite Data Ingestion", icon: Satellite, status: "active", desc: "Real-time ISRO/NASA feed" },
    { id: 2, name: "Weather Pattern Analysis", icon: CloudRain, status: "active", desc: "IMD forecast integration" },
    { id: 3, name: "Disaster Detection Agent", icon: Cpu, status: "processing", desc: "AI anomaly detection" },
    { id: 4, name: "Risk Assessment Agent", icon: ShieldAlert, status: "offline", desc: "Vulnerability mapping" },
    { id: 5, name: "Impact Prediction Agent", icon: BarChart3, status: "offline", desc: "Population & asset risk" },
    { id: 6, name: "Resource Allocation Agent", icon: Truck, status: "offline", desc: "Logistics optimization" },
    { id: 7, name: "Route Planning Agent", icon: Route, status: "offline", desc: "Evacuation pathfinding" },
    { id: 8, name: "Report Generation Agent", icon: FileText, status: "offline", desc: "Automated sitreps" },
  ];

  // Simulate pipeline processing
  useEffect(() => {
    const interval = setInterval(() => {
      setActiveStep((prev) => (prev < agents.length - 1 ? prev + 1 : 0));
    }, 2000);
    return () => clearInterval(interval);
  }, []);

  return (
    <div className="space-y-6">
      <div className="flex justify-between items-center">
        <div>
          <h2 className="text-3xl font-bold tracking-tight">AI Agent Pipeline</h2>
          <p className="text-muted-foreground">Live view of the autonomous disaster intelligence engine.</p>
        </div>
        <div className="flex items-center space-x-2">
          <span className="relative flex h-3 w-3">
            <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-green-400 opacity-75"></span>
            <span className="relative inline-flex rounded-full h-3 w-3 bg-green-500"></span>
          </span>
          <span className="text-sm font-medium">Engine Active</span>
        </div>
      </div>

      <Card className="border-primary/20 bg-card">
        <CardHeader>
          <CardTitle>Autonomous Processing Flow</CardTitle>
          <CardDescription>Multi-agent system converting raw satellite and weather data into actionable emergency response.</CardDescription>
        </CardHeader>
        <CardContent>
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4 relative">
            {agents.map((agent, index) => {
              const isActive = index === activeStep;
              const isCompleted = index < activeStep;
              
              let statusColor = "bg-muted text-muted-foreground";
              let badgeText = "Offline";
              let badgeVariant: "outline" | "default" | "secondary" | "destructive" = "outline";

              if (isActive) {
                statusColor = "bg-primary text-primary-foreground shadow-[0_0_15px_rgba(var(--primary),0.5)] border-primary";
                badgeText = "Processing";
                badgeVariant = "default";
              } else if (isCompleted) {
                statusColor = "bg-green-500/10 text-green-500 border-green-500/50";
                badgeText = "Active";
                badgeVariant = "secondary";
              }

              return (
                <div key={agent.id} className="relative">
                  <motion.div 
                    className={`p-4 rounded-xl border flex flex-col items-center text-center space-y-3 transition-colors duration-500 ${statusColor}`}
                    animate={{ scale: isActive ? 1.05 : 1 }}
                  >
                    <agent.icon className={`h-8 w-8 ${isActive ? 'animate-pulse' : ''}`} />
                    <div>
                      <h3 className="font-semibold text-sm">{agent.name}</h3>
                      <p className="text-xs opacity-80 mt-1">{agent.desc}</p>
                    </div>
                    <Badge variant={badgeVariant} className="mt-2 text-[10px] uppercase tracking-wider">{badgeText}</Badge>
                  </motion.div>
                  
                  {/* Connector Arrow (Desktop) */}
                  {index % 4 !== 3 && index !== agents.length - 1 && (
                    <div className="hidden lg:flex absolute top-1/2 -right-4 -translate-y-1/2 z-10">
                      <ArrowRight className={`h-6 w-6 ${isCompleted ? 'text-green-500' : 'text-muted-foreground'}`} />
                    </div>
                  )}
                </div>
              );
            })}
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
