import { useState } from "react";
import { motion } from "framer-motion";
import { Bell, ShieldAlert, Waves, Wind, Zap, CloudRain, CheckCircle2, Clock, Send, X } from "lucide-react";
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { mockAlerts } from "@/services/mockData";

const TYPE_ICONS: Record<string, React.ReactNode> = {
  Flood: <Waves className="h-5 w-5" />,
  Cyclone: <Wind className="h-5 w-5" />,
  Earthquake: <Zap className="h-5 w-5" />,
  "Heavy Rainfall": <CloudRain className="h-5 w-5" />,
  Tsunami: <Waves className="h-5 w-5" />,
};

const LEVEL_STYLES: Record<string, string> = {
  Critical: "border-l-red-500 bg-red-500/5",
  High: "border-l-orange-500 bg-orange-500/5",
  Medium: "border-l-yellow-500 bg-yellow-500/5",
  Low: "border-l-green-500 bg-green-500/5",
};

const ICON_BG: Record<string, string> = {
  Critical: "bg-red-500/20 text-red-400",
  High: "bg-orange-500/20 text-orange-400",
  Medium: "bg-yellow-500/20 text-yellow-400",
  Low: "bg-green-500/20 text-green-400",
};

export default function Alerts() {
  const [acknowledged, setAcknowledged] = useState<Set<string>>(new Set());
  const [showSmsModal, setShowSmsModal] = useState(false);
  const [smsMessage, setSmsMessage] = useState("🚨 EMERGENCY ALERT: Disaster alert from Command Center! Please take necessary precautions.");
  const [smsSending, setSmsSending] = useState(false);
  const [smsResult, setSmsResult] = useState<{ success: boolean; count?: number; error?: string } | null>(null);

  const ack = (id: string) => setAcknowledged((prev) => new Set([...prev, id]));

  const sendSmsAlert = async () => {
    setSmsSending(true);
    setSmsResult(null);
    try {
      const token = localStorage.getItem("token");
      const response = await fetch("http://localhost:8000/api/alerts/send-alert", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          "authorization": `Bearer ${token}`,
        },
        body: JSON.stringify(smsMessage),
      });
      const data = await response.json();
      if (response.ok) {
        setSmsResult({ success: true, count: data.details?.sms_dispatched_count });
      } else {
        setSmsResult({ success: false, error: data.detail || "Failed to send SMS" });
      }
    } catch (err) {
      setSmsResult({ success: false, error: "Network error. Is backend running?" });
    } finally {
      setSmsSending(false);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-3xl font-bold tracking-tight">Active Alerts</h2>
          <p className="text-muted-foreground mt-1">Unacknowledged emergency alerts requiring command center action</p>
        </div>
        <div className="flex items-center gap-3">
          <button
            onClick={() => { setShowSmsModal(true); setSmsResult(null); }}
            className="flex items-center gap-2 px-4 py-2 bg-red-600 hover:bg-red-700 text-white text-sm font-semibold rounded-lg transition-all shadow-lg shadow-red-500/20"
          >
            <Send className="h-4 w-4" />
            📢 Broadcast SMS Alert
          </button>
          <Badge variant="destructive" className="animate-pulse text-sm px-3 py-1">
            {mockAlerts.length - acknowledged.size} Active
          </Badge>
        </div>
      </div>

      {/* SMS Broadcast Modal */}
      {showSmsModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 backdrop-blur-sm">
          <motion.div
            initial={{ opacity: 0, scale: 0.9 }}
            animate={{ opacity: 1, scale: 1 }}
            className="bg-zinc-900 border border-red-500/30 rounded-2xl p-6 w-full max-w-lg shadow-2xl mx-4"
          >
            <div className="flex items-center justify-between mb-4">
              <h3 className="text-xl font-bold flex items-center gap-2">
                <Bell className="h-5 w-5 text-red-400 animate-pulse" />
                Broadcast Emergency SMS
              </h3>
              <button onClick={() => setShowSmsModal(false)} className="text-muted-foreground hover:text-white">
                <X className="h-5 w-5" />
              </button>
            </div>

            <p className="text-sm text-muted-foreground mb-4">
              This will send an SMS to <span className="text-white font-semibold">all 5 registered contacts</span> immediately via Twilio.
            </p>

            <textarea
              value={smsMessage}
              onChange={(e) => setSmsMessage(e.target.value)}
              rows={4}
              className="w-full bg-zinc-800 border border-zinc-700 rounded-lg p-3 text-sm text-white resize-none focus:outline-none focus:border-red-500 mb-4"
              placeholder="Type your emergency message..."
            />

            {smsResult && (
              <div className={`mb-4 p-3 rounded-lg text-sm font-medium ${
                smsResult.success
                  ? "bg-green-500/20 text-green-400 border border-green-500/30"
                  : "bg-red-500/20 text-red-400 border border-red-500/30"
              }`}>
                {smsResult.success
                  ? `✅ Success! SMS sent to ${smsResult.count} contacts!`
                  : `❌ Error: ${smsResult.error}`}
              </div>
            )}

            <div className="flex gap-3">
              <button
                onClick={() => setShowSmsModal(false)}
                className="flex-1 px-4 py-2 border border-zinc-700 text-sm rounded-lg hover:bg-zinc-800 transition-all"
              >
                Cancel
              </button>
              <button
                onClick={sendSmsAlert}
                disabled={smsSending || !smsMessage.trim()}
                className="flex-1 px-4 py-2 bg-red-600 hover:bg-red-700 disabled:opacity-50 text-white text-sm font-semibold rounded-lg transition-all flex items-center justify-center gap-2"
              >
                {smsSending ? (
                  <><span className="animate-spin">⏳</span> Sending...</>
                ) : (
                  <><Send className="h-4 w-4" /> Send to All Contacts</>
                )}
              </button>
            </div>
          </motion.div>
        </div>
      )}

      {/* Summary row */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
        {["Critical", "High", "Medium", "Low"].map((level) => {
          const count = mockAlerts.filter((a) => a.level === level).length;
          const unacked = mockAlerts.filter((a) => a.level === level && !acknowledged.has(a.id)).length;
          return (
            <Card key={level} className={`border-l-4 ${LEVEL_STYLES[level]}`}>
              <CardContent className="pt-4 pb-4">
                <p className="text-xs text-muted-foreground">{level} Alerts</p>
                <p className="text-2xl font-bold">{count}</p>
                <p className="text-xs text-muted-foreground">{unacked} unacknowledged</p>
              </CardContent>
            </Card>
          );
        })}
      </div>

      {/* Alert list */}
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <Bell className="h-5 w-5 text-destructive animate-pulse" /> Emergency Broadcast Feed
          </CardTitle>
          <CardDescription>Sorted by severity. Acknowledge each alert to mark it as received by command.</CardDescription>
        </CardHeader>
        <CardContent className="space-y-3">
          {mockAlerts.map((alert, i) => {
            const isAcked = acknowledged.has(alert.id);
            return (
              <motion.div
                key={alert.id}
                initial={{ opacity: 0, x: -20 }}
                animate={{ opacity: isAcked ? 0.5 : 1, x: 0 }}
                transition={{ delay: i * 0.06 }}
                className={`flex items-start gap-4 p-4 rounded-xl border-l-4 ${LEVEL_STYLES[alert.level]} ${isAcked ? "opacity-50" : ""}`}
              >
                <div className={`p-2 rounded-lg shrink-0 ${ICON_BG[alert.level]}`}>
                  {TYPE_ICONS[alert.type] ?? <ShieldAlert className="h-5 w-5" />}
                </div>
                <div className="flex-1 min-w-0">
                  <div className="flex flex-wrap items-center gap-2 mb-1">
                    <span className="font-bold text-sm">{alert.type} Alert</span>
                    <Badge variant={alert.level === "Critical" ? "destructive" : "outline"} className="text-[10px]">{alert.level}</Badge>
                    <span className="text-xs text-muted-foreground ml-auto flex items-center gap-1">
                      <Clock className="h-3 w-3" />
                      {new Date(alert.issued).toLocaleTimeString("en-IN", { hour: "2-digit", minute: "2-digit" })}
                    </span>
                  </div>
                  <p className="text-xs text-muted-foreground mb-1">📍 {alert.region}</p>
                  <p className="text-sm leading-relaxed">{alert.message}</p>
                </div>
                <button
                  onClick={() => ack(alert.id)}
                  disabled={isAcked}
                  className={`shrink-0 flex items-center gap-1.5 text-xs px-3 py-1.5 rounded-lg border font-medium transition-all ${
                    isAcked
                      ? "border-green-500/30 text-green-400 bg-green-500/10 cursor-not-allowed"
                      : "border-border text-muted-foreground hover:border-primary hover:text-primary"
                  }`}
                >
                  <CheckCircle2 className="h-3.5 w-3.5" />
                  {isAcked ? "Acknowledged" : "Acknowledge"}
                </button>
              </motion.div>
            );
          })}
        </CardContent>
      </Card>
    </div>
  );
}
