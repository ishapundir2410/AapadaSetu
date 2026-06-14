import { useState } from "react";
import { motion } from "framer-motion";
import { Package, Hospital, Tent, Truck, Pencil, Check, X } from "lucide-react";
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { Progress } from "@/components/ui/progress";
import { Input } from "@/components/ui/input";

import { mockHospitals, mockReliefCamps, mockInventory } from "@/services/mockData";

export default function ResourceManagement() {
  const [inventory, setInventory] = useState(mockInventory);
  const [editingId, setEditingId] = useState<string | null>(null);
  const [editValue, setEditValue] = useState<number>(0);

  const startEdit = (id: string, current: number) => {
    setEditingId(id);
    setEditValue(current);
  };

  const saveEdit = (id: string) => {
    setInventory((prev) =>
      prev.map((item) => item.id === id ? { ...item, deployed: editValue, available: item.total - editValue } : item)
    );
    setEditingId(null);
  };

  const categoryColors: Record<string, string> = {
    Rescue: "bg-blue-500/10 text-blue-400 border-blue-500/30",
    Food: "bg-emerald-500/10 text-emerald-400 border-emerald-500/30",
    Water: "bg-cyan-500/10 text-cyan-400 border-cyan-500/30",
    Medical: "bg-red-500/10 text-red-400 border-red-500/30",
    Shelter: "bg-yellow-500/10 text-yellow-400 border-yellow-500/30",
    Equipment: "bg-purple-500/10 text-purple-400 border-purple-500/30",
    Communication: "bg-orange-500/10 text-orange-400 border-orange-500/30",
  };

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-3xl font-bold tracking-tight">Resource Management</h2>
        <p className="text-muted-foreground mt-1">Inventory control, hospital & relief camp status — nationwide view</p>
      </div>

      {/* Summary Cards */}
      <div className="grid gap-4 md:grid-cols-4">
        <Card className="bg-blue-500/5 border-blue-500/20">
          <CardContent className="pt-5 pb-4 flex items-center gap-4">
            <Hospital className="h-8 w-8 text-blue-400" />
            <div>
              <p className="text-2xl font-bold">{mockHospitals.length}</p>
              <p className="text-xs text-muted-foreground">Activated Hospitals</p>
            </div>
          </CardContent>
        </Card>
        <Card className="bg-green-500/5 border-green-500/20">
          <CardContent className="pt-5 pb-4 flex items-center gap-4">
            <Tent className="h-8 w-8 text-green-400" />
            <div>
              <p className="text-2xl font-bold">{mockReliefCamps.length}</p>
              <p className="text-xs text-muted-foreground">Active Relief Camps</p>
            </div>
          </CardContent>
        </Card>
        <Card className="bg-orange-500/5 border-orange-500/20">
          <CardContent className="pt-5 pb-4 flex items-center gap-4">
            <Truck className="h-8 w-8 text-orange-400" />
            <div>
              <p className="text-2xl font-bold">980</p>
              <p className="text-xs text-muted-foreground">Rescue Vehicles Active</p>
            </div>
          </CardContent>
        </Card>
        <Card className="bg-purple-500/5 border-purple-500/20">
          <CardContent className="pt-5 pb-4 flex items-center gap-4">
            <Package className="h-8 w-8 text-purple-400" />
            <div>
              <p className="text-2xl font-bold">{mockInventory.length}</p>
              <p className="text-xs text-muted-foreground">Inventory Categories</p>
            </div>
          </CardContent>
        </Card>
      </div>

      <Tabs defaultValue="inventory">
        <TabsList className="grid w-full grid-cols-3 max-w-md">
          <TabsTrigger value="inventory">Inventory</TabsTrigger>
          <TabsTrigger value="hospitals">Hospitals</TabsTrigger>
          <TabsTrigger value="camps">Relief Camps</TabsTrigger>
        </TabsList>

        {/* Inventory Tab */}
        <TabsContent value="inventory" className="mt-4">
          <Card>
            <CardHeader>
              <CardTitle>Live Inventory Tracker</CardTitle>
              <CardDescription>Click the edit icon to update deployment counts in real-time.</CardDescription>
            </CardHeader>
            <CardContent>
              <div className="space-y-3">
                {inventory.map((item, i) => {
                  const pct = Math.round((item.deployed / item.total) * 100);
                  return (
                    <motion.div
                      key={item.id}
                      initial={{ opacity: 0, y: 8 }}
                      animate={{ opacity: 1, y: 0 }}
                      transition={{ delay: i * 0.05 }}
                      className="grid grid-cols-12 items-center gap-3 p-4 rounded-xl bg-secondary/30 hover:bg-secondary/50 transition-colors"
                    >
                      <div className="col-span-3">
                        <p className="font-semibold text-sm">{item.name}</p>
                        <span className={`text-[10px] font-medium px-2 py-0.5 rounded-full border mt-1 inline-block ${categoryColors[item.category] ?? "bg-muted"}`}>
                          {item.category}
                        </span>
                      </div>
                      <div className="col-span-4 space-y-1">
                        <div className="flex justify-between text-xs text-muted-foreground">
                          <span>Deployed: {item.deployed.toLocaleString()} {item.unit}</span>
                          <span>{pct}%</span>
                        </div>
                        <Progress value={pct} className="h-1.5" />
                      </div>
                      <div className="col-span-2 text-center">
                        <p className="text-xs text-muted-foreground">Available</p>
                        <p className={`font-bold ${item.available < item.total * 0.15 ? "text-red-400" : "text-emerald-400"}`}>
                          {item.available.toLocaleString()}
                        </p>
                      </div>
                      <div className="col-span-2 text-center">
                        <p className="text-xs text-muted-foreground">Total</p>
                        <p className="font-semibold">{item.total.toLocaleString()}</p>
                      </div>
                      <div className="col-span-1 flex justify-end">
                        {editingId === item.id ? (
                          <div className="flex flex-col gap-1">
                            <Input
                              type="number"
                              value={editValue}
                              onChange={(e) => setEditValue(Number(e.target.value))}
                              className="h-6 w-20 text-xs"
                            />
                            <div className="flex gap-1">
                              <button onClick={() => saveEdit(item.id)} className="text-green-400 hover:text-green-300"><Check className="h-3 w-3" /></button>
                              <button onClick={() => setEditingId(null)} className="text-red-400 hover:text-red-300"><X className="h-3 w-3" /></button>
                            </div>
                          </div>
                        ) : (
                          <button onClick={() => startEdit(item.id, item.deployed)} className="text-muted-foreground hover:text-foreground transition-colors">
                            <Pencil className="h-4 w-4" />
                          </button>
                        )}
                      </div>
                    </motion.div>
                  );
                })}
              </div>
            </CardContent>
          </Card>
        </TabsContent>

        {/* Hospitals Tab */}
        <TabsContent value="hospitals" className="mt-4">
          <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
            {mockHospitals.map((h, i) => {
              const occupancy = Math.round(((h.beds - h.available) / h.beds) * 100);
              return (
                <motion.div key={h.id} initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: i * 0.07 }}>
                  <Card className="hover:border-primary/30 transition-colors">
                    <CardHeader className="pb-2">
                      <div className="flex items-start justify-between">
                        <div>
                          <CardTitle className="text-base">{h.name}</CardTitle>
                          <p className="text-xs text-muted-foreground mt-1">{h.district}</p>
                        </div>
                        <Badge variant={occupancy > 85 ? "destructive" : occupancy > 65 ? "secondary" : "outline"}>
                          {occupancy}% full
                        </Badge>
                      </div>
                    </CardHeader>
                    <CardContent className="space-y-3">
                      <Progress value={occupancy} className="h-1.5" />
                      <div className="grid grid-cols-2 text-sm gap-2">
                        <div>
                          <p className="text-xs text-muted-foreground">Total Beds</p>
                          <p className="font-semibold">{h.beds.toLocaleString()}</p>
                        </div>
                        <div>
                          <p className="text-xs text-muted-foreground">Available</p>
                          <p className={`font-semibold ${h.available < 150 ? "text-red-400" : "text-green-400"}`}>{h.available}</p>
                        </div>
                      </div>
                      <p className="text-xs text-muted-foreground">📞 {h.contact}</p>
                    </CardContent>
                  </Card>
                </motion.div>
              );
            })}
          </div>
        </TabsContent>

        {/* Camps Tab */}
        <TabsContent value="camps" className="mt-4">
          <div className="grid gap-4 md:grid-cols-2">
            {mockReliefCamps.map((camp, i) => {
              const occupancy = Math.round((camp.occupied / camp.capacity) * 100);
              return (
                <motion.div key={camp.id} initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: i * 0.07 }}>
                  <Card className="hover:border-primary/30 transition-colors">
                    <CardHeader className="pb-2">
                      <div className="flex items-start justify-between">
                        <div>
                          <CardTitle className="text-base flex items-center gap-2">
                            <Tent className="h-4 w-4 text-green-400" />
                            {camp.name}
                          </CardTitle>
                          <p className="text-xs text-muted-foreground mt-1">{camp.district}</p>
                        </div>
                        <Badge variant={occupancy > 85 ? "destructive" : occupancy > 65 ? "secondary" : "outline"}>
                          {occupancy}%
                        </Badge>
                      </div>
                    </CardHeader>
                    <CardContent className="space-y-3">
                      <Progress value={occupancy} className="h-1.5" />
                      <div className="grid grid-cols-3 text-sm gap-2">
                        <div>
                          <p className="text-xs text-muted-foreground">Capacity</p>
                          <p className="font-semibold">{camp.capacity.toLocaleString()}</p>
                        </div>
                        <div>
                          <p className="text-xs text-muted-foreground">Occupied</p>
                          <p className="font-semibold text-orange-400">{camp.occupied.toLocaleString()}</p>
                        </div>
                        <div>
                          <p className="text-xs text-muted-foreground">Free</p>
                          <p className={`font-semibold ${(camp.capacity - camp.occupied) < 100 ? "text-red-400" : "text-green-400"}`}>
                            {(camp.capacity - camp.occupied).toLocaleString()}
                          </p>
                        </div>
                      </div>
                      <p className="text-xs text-muted-foreground">📞 {camp.contact}</p>
                    </CardContent>
                  </Card>
                </motion.div>
              );
            })}
          </div>
        </TabsContent>
      </Tabs>
    </div>
  );
}
