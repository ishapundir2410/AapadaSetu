import { Outlet, Navigate, NavLink } from "react-router-dom";
import { useAppStore } from "@/store";
import {
  ShieldAlert, Activity, Map as MapIcon, Users, Settings, LogOut, Package,
  FileText, Bell, Brain, BarChart3, ChevronRight
} from "lucide-react";
import { cn } from "@/lib/utils";

const navItems = [
  { name: "Overview", icon: Activity, path: "/admin" },
  { name: "Disaster Map", icon: MapIcon, path: "/admin/map" },
  { name: "Risk Analysis", icon: BarChart3, path: "/admin/risk" },
  { name: "Resource Management", icon: Package, path: "/admin/resources" },
  { name: "Agent Monitoring", icon: Brain, path: "/admin/agents" },
  { name: "Reports", icon: FileText, path: "/admin/reports" },
  { name: "Alerts", icon: Bell, path: "/admin/alerts" },
  { name: "User Management", icon: Users, path: "/admin/users" },
];

export default function AdminLayout() {
  const { user, isAuthenticated, logout } = useAppStore();

  if (!isAuthenticated || user?.role !== "admin") {
    return <Navigate to="/login" replace />;
  }

  return (
    <div className="flex h-screen bg-background text-foreground overflow-hidden">
      {/* Sidebar */}
      <aside className="w-64 border-r border-border bg-card flex flex-col shrink-0">
        {/* Logo */}
        <div className="h-16 flex items-center px-6 border-b border-border gap-3 shrink-0">
          <div className="p-1.5 rounded-lg bg-red-500/10">
            <ShieldAlert className="h-5 w-5 text-red-400" />
          </div>
          <div>
            <p className="font-bold text-sm leading-none">AapadaSetu</p>
            <p className="text-[10px] text-muted-foreground mt-0.5 uppercase tracking-widest">Command Center</p>
          </div>
        </div>

        {/* Nav */}
        <nav className="flex-1 overflow-y-auto py-4 px-3">
          <p className="text-[10px] text-muted-foreground uppercase tracking-widest px-3 mb-2">Operations</p>
          <ul className="space-y-0.5">
            {navItems.map((item) => (
              <li key={item.name}>
                <NavLink
                  to={item.path}
                  end={item.path === "/admin"}
                  className={({ isActive }) =>
                    cn(
                      "flex items-center justify-between px-3 py-2.5 text-sm font-medium rounded-lg transition-all group",
                      isActive
                        ? "bg-primary/10 text-primary border border-primary/20"
                        : "text-muted-foreground hover:bg-secondary hover:text-foreground"
                    )
                  }
                >
                  <div className="flex items-center gap-3">
                    <item.icon className="h-4 w-4 shrink-0" />
                    {item.name}
                  </div>
                  <ChevronRight className="h-3 w-3 opacity-0 group-hover:opacity-100 transition-opacity" />
                </NavLink>
              </li>
            ))}
          </ul>
        </nav>

        {/* Footer */}
        <div className="p-4 border-t border-border shrink-0">
          <div className="flex items-center gap-3 mb-3">
            <div className="w-8 h-8 rounded-full bg-gradient-to-br from-primary/50 to-primary/20 flex items-center justify-center text-primary font-bold text-sm shrink-0">
              {user.name.charAt(0)}
            </div>
            <div className="min-w-0">
              <p className="text-sm font-semibold truncate">{user.name}</p>
              <p className="text-[10px] text-muted-foreground">NDMA Administrator</p>
            </div>
          </div>
          <button
            onClick={logout}
            className="flex w-full items-center gap-3 px-3 py-2 text-sm font-medium text-red-400 hover:bg-red-500/10 rounded-lg transition-colors"
          >
            <LogOut className="h-4 w-4" />
            Sign Out
          </button>
        </div>
      </aside>

      {/* Main Content */}
      <main className="flex-1 flex flex-col h-screen overflow-hidden min-w-0">
        {/* Topbar */}
        <header className="h-16 border-b border-border bg-card/50 flex items-center justify-between px-6 shrink-0 backdrop-blur-sm">
          <div className="flex items-center gap-3">
            <span className="text-xs font-medium text-muted-foreground bg-secondary px-3 py-1 rounded-full">
              🇮🇳 National Disaster Management Authority
            </span>
          </div>
          <div className="flex items-center space-x-2">
            <NavLink to="/admin/alerts" className="relative p-2 text-muted-foreground hover:text-foreground rounded-lg hover:bg-secondary transition-colors">
              <Bell className="h-5 w-5" />
              <span className="absolute top-1.5 right-1.5 h-2 w-2 rounded-full bg-red-500 animate-pulse" />
            </NavLink>
            <button className="p-2 text-muted-foreground hover:text-foreground rounded-lg hover:bg-secondary transition-colors">
              <Settings className="h-5 w-5" />
            </button>
          </div>
        </header>

        {/* Page Content */}
        <div className="flex-1 overflow-auto p-6">
          <Outlet />
        </div>
      </main>
    </div>
  );
}
