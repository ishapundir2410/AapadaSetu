import { useState } from "react";
import { motion } from "framer-motion";
import { Users, UserCheck, Search, Shield, MapPin } from "lucide-react";
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Input } from "@/components/ui/input";

const mockUsers = [
  { id: "u1", name: "Priya Sharma", state: "Maharashtra", district: "Mumbai", category: "Pregnant", risk: "High", registered: "2026-06-10" },
  { id: "u2", name: "Ramesh Patel", state: "Gujarat", district: "Surat", category: "Senior Citizen", risk: "Medium", registered: "2026-06-09" },
  { id: "u3", name: "Anita Devi", state: "Bihar", district: "Patna", category: "Differently Abled", risk: "High", registered: "2026-06-11" },
  { id: "u4", name: "Mohammed Ali", state: "Odisha", district: "Cuttack", category: "General", risk: "Critical", registered: "2026-06-11" },
  { id: "u5", name: "Lakshmi S.", state: "Tamil Nadu", district: "Chennai", category: "Child Below 5", risk: "Low", registered: "2026-06-08" },
  { id: "u6", name: "David Fernandez", state: "Goa", district: "Panaji", category: "General", risk: "Low", registered: "2026-06-07" },
];

const RISK_BADGE: Record<string, "destructive" | "secondary" | "outline" | "default"> = {
  Critical: "destructive",
  High: "secondary",
  Medium: "outline",
  Low: "default",
};

const CATEGORY_COLORS: Record<string, string> = {
  Pregnant: "bg-pink-500/10 text-pink-400",
  "Senior Citizen": "bg-blue-500/10 text-blue-400",
  "Differently Abled": "bg-purple-500/10 text-purple-400",
  "Child Below 5": "bg-yellow-500/10 text-yellow-400",
  General: "bg-gray-500/10 text-gray-400",
};

export default function UserManagement() {
  const [search, setSearch] = useState("");
  const filtered = mockUsers.filter(
    (u) => u.name.toLowerCase().includes(search.toLowerCase()) || u.district.toLowerCase().includes(search.toLowerCase())
  );

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-3xl font-bold tracking-tight">User Management</h2>
        <p className="text-muted-foreground mt-1">Registered citizens — priority categories and current risk exposure</p>
      </div>

      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
        {[
          { label: "Total Registered", value: mockUsers.length, icon: Users, color: "text-blue-400" },
          { label: "High Priority", value: mockUsers.filter((u) => u.category !== "General").length, icon: Shield, color: "text-orange-400" },
          { label: "At-Risk Users", value: mockUsers.filter((u) => u.risk === "High" || u.risk === "Critical").length, icon: UserCheck, color: "text-red-400" },
          { label: "States Covered", value: new Set(mockUsers.map((u) => u.state)).size, icon: MapPin, color: "text-green-400" },
        ].map((card) => (
          <Card key={card.label}>
            <CardContent className="pt-5 pb-4 flex items-center gap-4">
              <card.icon className={`h-8 w-8 ${card.color}`} />
              <div>
                <p className="text-2xl font-bold">{card.value}</p>
                <p className="text-xs text-muted-foreground">{card.label}</p>
              </div>
            </CardContent>
          </Card>
        ))}
      </div>

      <Card>
        <CardHeader>
          <div className="flex items-center justify-between gap-4">
            <div>
              <CardTitle>Registered Citizens</CardTitle>
              <CardDescription>Priority users with special vulnerability categories</CardDescription>
            </div>
            <div className="relative w-64">
              <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-muted-foreground" />
              <Input placeholder="Search by name or district..." className="pl-9" value={search} onChange={(e) => setSearch(e.target.value)} />
            </div>
          </div>
        </CardHeader>
        <CardContent>
          <div className="rounded-lg overflow-hidden border border-border">
            <table className="w-full text-sm">
              <thead>
                <tr className="bg-secondary/50 text-muted-foreground text-xs uppercase tracking-wider">
                  <th className="px-4 py-3 text-left">Name</th>
                  <th className="px-4 py-3 text-left">Location</th>
                  <th className="px-4 py-3 text-left">Category</th>
                  <th className="px-4 py-3 text-left">Risk Level</th>
                  <th className="px-4 py-3 text-left">Registered</th>
                </tr>
              </thead>
              <tbody>
                {filtered.map((u, i) => (
                  <motion.tr
                    key={u.id}
                    initial={{ opacity: 0 }}
                    animate={{ opacity: 1 }}
                    transition={{ delay: i * 0.04 }}
                    className="border-t border-border hover:bg-secondary/30 transition-colors"
                  >
                    <td className="px-4 py-3 font-medium">{u.name}</td>
                    <td className="px-4 py-3 text-muted-foreground">{u.district}, {u.state}</td>
                    <td className="px-4 py-3">
                      <span className={`px-2 py-0.5 rounded-full text-[10px] font-medium ${CATEGORY_COLORS[u.category]}`}>{u.category}</span>
                    </td>
                    <td className="px-4 py-3">
                      <Badge variant={RISK_BADGE[u.risk]}>{u.risk}</Badge>
                    </td>
                    <td className="px-4 py-3 text-muted-foreground">{u.registered}</td>
                  </motion.tr>
                ))}
              </tbody>
            </table>
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
