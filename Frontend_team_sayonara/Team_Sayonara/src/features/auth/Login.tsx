import { useState } from "react";
import { useNavigate, Link } from "react-router-dom";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { useAppStore } from "@/store";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { ShieldCheck, Loader2 } from "lucide-react";
import { useToast } from "@/hooks/use-toast";
import { loginSchema, type LoginFormValues } from "./schema";

export default function Login() {
  const navigate = useNavigate();
  const login = useAppStore((state) => state.login);
  const { toast } = useToast();
  
  const [isLoading, setIsLoading] = useState(false);
  const [activeTab, setActiveTab] = useState<"citizen" | "admin">("citizen");

  const {
    register,
    handleSubmit,
    formState: { errors },
  } = useForm<LoginFormValues>({
    resolver: zodResolver(loginSchema),
  });

const onSubmit = async (data: LoginFormValues) => {
    setIsLoading(true);
    try {
      const res = await fetch("http://localhost:8000/api/auth/login", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ email: data.id, password: data.password })
      });

      if (!res.ok) throw new Error("Invalid credentials");

      const result = await res.json();
      
      localStorage.setItem("token", result.access_token || result.token || "");
      
      login({
        id: data.id,
        name: activeTab === 'admin' ? "Commander Node" : "Citizen Node",
        role: activeTab === 'citizen' ? 'user' : 'admin',
        district: activeTab === 'citizen' ? "Mumbai" : undefined
      });

      toast({
        title: "Authentication Successful",
        description: `Secure channel established for ${activeTab.toUpperCase()}.`,
      });

      navigate(activeTab === 'admin' ? '/admin' : '/citizen');

    } catch (err) {
      toast({
        title: "Login Failed",
        description: "Invalid credentials. Please try again.",
        variant: "destructive"
      });
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="p-8 w-full">
      <div className="flex flex-col items-center justify-center space-y-4 mb-8">
        <div className="w-16 h-16 bg-blue-500/10 rounded-full flex items-center justify-center border border-blue-500/30">
          <ShieldCheck className="w-8 h-8 text-blue-500" />
        </div>
        <div className="text-center">
          <h2 className="text-2xl font-bold tracking-tight text-white">Secure Access Node</h2>
          <p className="text-slate-400 text-sm mt-1">Authenticate to connect to the National Command Center</p>
        </div>
      </div>

      <Tabs 
        defaultValue="citizen" 
        className="w-full"
        onValueChange={(val) => setActiveTab(val as "citizen" | "admin")}
      >
        <TabsList className="grid w-full grid-cols-2 mb-8 bg-slate-900 border border-slate-800">
          <TabsTrigger 
            value="citizen" 
            className="data-[state=active]:bg-blue-600 data-[state=active]:text-white text-slate-400"
          >
            Citizen Portal
          </TabsTrigger>
          <TabsTrigger 
            value="admin"
            className="data-[state=active]:bg-red-900 data-[state=active]:text-red-50 text-slate-400"
          >
            Admin Command
          </TabsTrigger>
        </TabsList>
        
        <form onSubmit={handleSubmit(onSubmit)} className="space-y-6">
          <TabsContent value="citizen" className="space-y-4 mt-0">
            <div className="space-y-2">
              <Label htmlFor="id" className="text-slate-300">User ID / Email</Label>
              <Input 
                id="id" 
                placeholder="Enter your citizen ID or email" 
                className="bg-slate-900 border-slate-700 text-slate-100 placeholder:text-slate-500 focus-visible:ring-blue-500"
                {...register("id")}
              />
              {errors.id && <p className="text-red-400 text-xs">{errors.id.message}</p>}
            </div>
            <div className="space-y-2">
              <div className="flex items-center justify-between">
                <Label htmlFor="password" className="text-slate-300">Password</Label>
                <Link to="#" className="text-xs text-blue-400 hover:text-blue-300 hover:underline">
                  Forgot Password?
                </Link>
              </div>
              <Input 
                id="password" 
                type="password" 
                placeholder="••••••••" 
                className="bg-slate-900 border-slate-700 text-slate-100 placeholder:text-slate-500 focus-visible:ring-blue-500"
                {...register("password")}
              />
              {errors.password && <p className="text-red-400 text-xs">{errors.password.message}</p>}
            </div>
          </TabsContent>
          
          <TabsContent value="admin" className="space-y-4 mt-0">
            <div className="space-y-2">
              <Label htmlFor="admin-id" className="text-slate-300">Govt. ID / Official Email</Label>
              <Input 
                id="admin-id" 
                placeholder="officer@ndma.gov.in" 
                className="bg-slate-900 border-slate-700 text-slate-100 placeholder:text-slate-500 focus-visible:ring-red-500"
                {...register("id")}
              />
              {errors.id && <p className="text-red-400 text-xs">{errors.id.message}</p>}
            </div>
            <div className="space-y-2">
              <div className="flex items-center justify-between">
                <Label htmlFor="admin-password" className="text-slate-300">Security Clearance Key</Label>
              </div>
              <Input 
                id="admin-password" 
                type="password" 
                placeholder="••••••••" 
                className="bg-slate-900 border-slate-700 text-slate-100 placeholder:text-slate-500 focus-visible:ring-red-500"
                {...register("password")}
              />
              {errors.password && <p className="text-red-400 text-xs">{errors.password.message}</p>}
            </div>
          </TabsContent>

          <div className="flex items-center space-x-2 pt-2">
            <input 
              type="checkbox" 
              id="remember" 
              className="rounded border-slate-700 bg-slate-900 text-blue-500 focus:ring-blue-500/50 h-4 w-4"
              {...register("rememberMe")}
            />
            <Label htmlFor="remember" className="text-sm font-medium leading-none peer-disabled:cursor-not-allowed peer-disabled:opacity-70 text-slate-400">
              Remember my credentials
            </Label>
          </div>
          
          <Button 
            type="submit" 
            className={`w-full py-6 text-md font-semibold transition-all ${
              activeTab === 'admin' 
                ? 'bg-red-700 hover:bg-red-600 text-white shadow-[0_0_15px_rgba(220,38,38,0.3)] hover:shadow-[0_0_25px_rgba(220,38,38,0.5)]' 
                : 'bg-blue-600 hover:bg-blue-500 text-white shadow-[0_0_15px_rgba(37,99,235,0.3)] hover:shadow-[0_0_25px_rgba(37,99,235,0.5)]'
            }`} 
            disabled={isLoading}
          >
            {isLoading ? (
              <span className="flex items-center gap-2">
                <Loader2 className="h-5 w-5 animate-spin" />
                Establishing Secure Link...
              </span>
            ) : "Login to Platform"}
          </Button>

          {activeTab === 'citizen' && (
            <div className="text-center mt-6 pt-4 border-t border-slate-800">
              <p className="text-sm text-slate-400">
                New to AapadaSetu?{" "}
                <Link to="/register" className="text-blue-400 hover:text-blue-300 font-medium hover:underline transition-colors">
                  Register here
                </Link>
              </p>
            </div>
          )}
        </form>
      </Tabs>
    </div>
  );
}
