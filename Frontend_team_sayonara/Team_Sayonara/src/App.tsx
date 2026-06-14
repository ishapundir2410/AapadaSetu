import { BrowserRouter, Routes, Route, Navigate } from "react-router-dom";
import AuthLayout from "@/layouts/AuthLayout";
import AdminLayout from "@/layouts/AdminLayout";
import CitizenLayout from "@/layouts/CitizenLayout";
import Login from "@/features/auth/Login";
import Register from "@/features/auth/Register";

// Admin Pages
import AdminDashboard from "@/features/admin/AdminDashboard";
import AgentMonitoring from "@/features/admin/AgentMonitoring";
import RiskAnalysis from "@/features/admin/RiskAnalysis";
import ResourceManagement from "@/features/admin/ResourceManagement";
import Reports from "@/features/admin/Reports";
import Alerts from "@/features/admin/Alerts";
import UserManagement from "@/features/admin/UserManagement";
import DisasterMap from "@/features/admin/DisasterMap";

// Citizen Pages
import CitizenDashboard from "@/features/citizen/CitizenDashboard";
import SafeRouteFinder from "@/features/citizen/SafeRouteFinder";
import MyAreaRisk from "@/features/citizen/MyAreaRisk";
import EmergencyKit from "@/features/citizen/EmergencyKit";
import NearbyResources from "@/features/citizen/NearbyResources";

import { Toaster } from "@/components/ui/toaster";

export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<Navigate to="/login" replace />} />

        {/* Auth Routes */}
        <Route element={<AuthLayout />}>
          <Route path="/login" element={<Login />} />
          <Route path="/register" element={<Register />} />
        </Route>

        {/* Admin Routes */}
        <Route path="/admin" element={<AdminLayout />}>
          <Route index element={<AdminDashboard />} />
          <Route path="map" element={<DisasterMap />} />
          <Route path="resources" element={<ResourceManagement />} />
          <Route path="risk" element={<RiskAnalysis />} />
          <Route path="agents" element={<AgentMonitoring />} />
          <Route path="reports" element={<Reports />} />
          <Route path="alerts" element={<Alerts />} />
          <Route path="users" element={<UserManagement />} />
        </Route>

        {/* Citizen Routes */}
        <Route path="/citizen" element={<CitizenLayout />}>
          <Route index element={<CitizenDashboard />} />
          <Route path="risk" element={<MyAreaRisk />} />
          <Route path="route" element={<SafeRouteFinder />} />
          <Route path="resources" element={<NearbyResources />} />
          <Route path="emergency" element={<EmergencyKit />} />
        </Route>
      </Routes>
      <Toaster />
    </BrowserRouter>
  );
}
