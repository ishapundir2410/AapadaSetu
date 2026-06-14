import { useState } from "react";
import { motion } from "framer-motion";
import { useAppStore } from "@/store";
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Button } from "@/components/ui/button";
import { Shield, MapPin, UserSquare, Loader2 } from "lucide-react";

export default function CitizenOnboarding() {
  const { updateUser } = useAppStore();
  
  const [name, setName] = useState("");
  const [district, setDistrict] = useState("");
  const [category, setCategory] = useState("General");
  const [isLoading, setIsLoading] = useState(false);

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!name || !district) return;
    
    setIsLoading(true);
    // Simulate API delay
    setTimeout(() => {
      updateUser({
        name,
        district,
        category,
        isOnboarded: true
      });
      setIsLoading(false);
    }, 1200);
  };

  return (
    <div className="fixed inset-0 z-[100] bg-background/80 backdrop-blur-md flex items-center justify-center p-4">
      <motion.div initial={{ opacity: 0, scale: 0.95, y: 20 }} animate={{ opacity: 1, scale: 1, y: 0 }} className="w-full max-w-md">
        <Card className="shadow-2xl border-primary/20 bg-card/95">
          <CardHeader className="text-center pb-4 border-b border-border mb-4">
            <div className="w-12 h-12 bg-primary/10 rounded-full flex items-center justify-center mx-auto mb-3">
              <Shield className="w-6 h-6 text-primary" />
            </div>
            <CardTitle className="text-xl font-bold">Complete Your Profile</CardTitle>
            <CardDescription>
              We need a few details to provide you with accurate risk alerts and priority rescue services in an emergency.
            </CardDescription>
          </CardHeader>
          <CardContent>
            <form onSubmit={handleSubmit} className="space-y-4">
              <div className="space-y-2">
                <Label htmlFor="name" className="flex items-center gap-2">
                  <UserSquare className="w-4 h-4 text-muted-foreground" /> Full Name
                </Label>
                <Input id="name" required value={name} onChange={(e) => setName(e.target.value)} placeholder="e.g., Jane Doe" />
              </div>
              
              <div className="space-y-2">
                <Label htmlFor="district" className="flex items-center gap-2">
                  <MapPin className="w-4 h-4 text-muted-foreground" /> District / City
                </Label>
                <Input id="district" required value={district} onChange={(e) => setDistrict(e.target.value)} placeholder="e.g., Mumbai" />
              </div>
              
              <div className="space-y-2">
                <Label htmlFor="category">Priority Category</Label>
                <p className="text-[10px] text-muted-foreground mb-2 leading-tight">
                  This helps NDRF identify vulnerable individuals during evacuations.
                </p>
                <select
                  id="category"
                  value={category}
                  onChange={(e) => setCategory(e.target.value)}
                  className="w-full h-10 rounded-md border border-input bg-background px-3 py-2 text-sm ring-offset-background focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2"
                >
                  <option value="General">General</option>
                  <option value="Pregnant">Pregnant</option>
                  <option value="Senior Citizen">Senior Citizen (65+)</option>
                  <option value="Child Below 5">Infant / Child Below 5</option>
                  <option value="Differently Abled">Differently Abled</option>
                </select>
              </div>

              <Button type="submit" className="w-full mt-2" disabled={isLoading || !name || !district}>
                {isLoading ? <Loader2 className="w-4 h-4 mr-2 animate-spin" /> : null}
                {isLoading ? "Saving Profile..." : "Save & Continue to Dashboard"}
              </Button>
            </form>
          </CardContent>
        </Card>
      </motion.div>
    </div>
  );
}
