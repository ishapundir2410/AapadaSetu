// ─── Mock Data Store ────────────────────────────────────────────────
// Simulates the backend API responses for the AapadaSetu platform.

export const mockSummary = {
  activeDisasters: 4,
  highRiskRegions: 12,
  affectedPopulation: 1240000,
  resourcesDeployed: 8890,
  activeAgents: 6,
  criticalAlerts: 9,
};

export const mockLiveFeed = [
  { id: "lf1", time: "00:09", type: "Flood", region: "Assam, Jorhat", severity: "Critical", message: "Water level at 48.2m — Red Alert issued." },
  { id: "lf2", time: "00:04", type: "Cyclone", region: "Odisha, Bhubaneswar", severity: "High", message: "Cyclone DANA maintaining 185 km/h wind speed." },
  { id: "lf3", time: "23:57", type: "Earthquake", region: "Jammu, Reasi", severity: "Medium", message: "M4.2 tremor detected. No major structural damage reported." },
  { id: "lf4", time: "23:51", type: "Heavy Rainfall", region: "Mumbai, Maharashtra", severity: "High", message: "140mm rainfall in 6 hours. Waterlogging in 9 wards." },
  { id: "lf5", time: "23:44", type: "Tsunami", region: "Andaman & Nicobar", severity: "Medium", message: "Tsunami watch issued. Wave height 0.5m. Monitoring." },
  { id: "lf6", time: "23:38", type: "Flood", region: "Bihar, Patna", severity: "High", message: "Ganga breaches embankment at Digha Ghat." },
];

export const mockAlerts = [
  { id: "a1", level: "Critical", type: "Cyclone", region: "Odisha Coast", issued: "2026-06-11T23:55:00", message: "Evacuate coastal areas within 20km radius immediately." },
  { id: "a2", level: "High", type: "Flood", region: "Assam Valley", issued: "2026-06-11T23:30:00", message: "Brahmaputra crossing danger level. Deploy NDRF units." },
  { id: "a3", level: "High", type: "Heavy Rainfall", region: "Mumbai Metropolitan", issued: "2026-06-11T23:00:00", message: "IMD Orange Alert. Avoid low-lying areas." },
  { id: "a4", level: "Medium", type: "Earthquake", region: "J&K, Reasi", issued: "2026-06-11T22:45:00", message: "Post-M4.2 tremor monitoring active. Aftershocks possible." },
  { id: "a5", level: "Medium", type: "Tsunami", region: "Andaman Coast", issued: "2026-06-11T22:20:00", message: "Tsunami advisory. Move inland 500m from shoreline." },
];

export const mockDisasterTrendData = [
  { month: "Jan", Flood: 2, Earthquake: 1, Cyclone: 0, Tsunami: 0, Rainfall: 3 },
  { month: "Feb", Flood: 1, Earthquake: 2, Cyclone: 0, Tsunami: 1, Rainfall: 2 },
  { month: "Mar", Flood: 3, Earthquake: 1, Cyclone: 1, Tsunami: 0, Rainfall: 4 },
  { month: "Apr", Flood: 4, Earthquake: 3, Cyclone: 2, Tsunami: 0, Rainfall: 5 },
  { month: "May", Flood: 6, Earthquake: 2, Cyclone: 3, Tsunami: 1, Rainfall: 7 },
  { month: "Jun", Flood: 5, Earthquake: 4, Cyclone: 4, Tsunami: 1, Rainfall: 6 },
];

export const mockDisasterDistribution = [
  { name: "Flood", value: 35, color: "#3b82f6" },
  { name: "Cyclone", value: 25, color: "#8b5cf6" },
  { name: "Earthquake", value: 20, color: "#f59e0b" },
  { name: "Heavy Rainfall", value: 15, color: "#06b6d4" },
  { name: "Tsunami", value: 5, color: "#ef4444" },
];

export const mockResourceUtilization = [
  { name: "Hospitals", total: 420, deployed: 312 },
  { name: "Relief Camps", total: 890, deployed: 654 },
  { name: "Rescue Vehicles", total: 1200, deployed: 980 },
  { name: "Medical Teams", total: 340, deployed: 230 },
  { name: "Food Stocks (t)", total: 5000, deployed: 3800 },
];

export const mockHospitals = [
  { id: "h1", name: "AIIMS Bhubaneswar", district: "Bhubaneswar", beds: 850, available: 210, contact: "0674-2476789", lat: 20.28, lng: 85.82 },
  { id: "h2", name: "GMCH Guwahati", district: "Guwahati", beds: 650, available: 95, contact: "0361-2529457", lat: 26.18, lng: 91.75 },
  { id: "h3", name: "Patna Medical College", district: "Patna", beds: 950, available: 180, contact: "0612-2300900", lat: 25.59, lng: 85.14 },
  { id: "h4", name: "KEM Hospital Mumbai", district: "Mumbai", beds: 1800, available: 420, contact: "022-24107000", lat: 19.01, lng: 72.85 },
  { id: "h5", name: "JIPMER Puducherry", district: "Puducherry", beds: 1200, available: 310, contact: "0413-2272380", lat: 11.93, lng: 79.82 },
];

export const mockReliefCamps = [
  { id: "rc1", name: "Cuttack Stadium Camp", district: "Cuttack", capacity: 2000, occupied: 1450, contact: "06712-222200", lat: 20.46, lng: 85.87 },
  { id: "rc2", name: "Jorhat School Complex", district: "Jorhat", capacity: 800, occupied: 720, contact: "0376-2320543", lat: 26.75, lng: 94.22 },
  { id: "rc3", name: "Andheri Sports Complex", district: "Mumbai", capacity: 1500, occupied: 890, contact: "022-26834500", lat: 19.12, lng: 72.84 },
  { id: "rc4", name: "Gandhi Maidan Camp", district: "Patna", capacity: 3000, occupied: 2100, contact: "0612-2222310", lat: 25.61, lng: 85.16 },
];

export const mockInventory = [
  { id: "inv1", name: "NDRF Rescue Boats", category: "Rescue", total: 120, deployed: 98, available: 22, unit: "Units" },
  { id: "inv2", name: "Emergency Food Packets", category: "Food", total: 500000, deployed: 380000, available: 120000, unit: "Packets" },
  { id: "inv3", name: "Drinking Water (20L)", category: "Water", total: 85000, deployed: 62000, available: 23000, unit: "Cans" },
  { id: "inv4", name: "Medical First Aid Kits", category: "Medical", total: 18000, deployed: 13500, available: 4500, unit: "Kits" },
  { id: "inv5", name: "Life Jackets", category: "Rescue", total: 45000, deployed: 32000, available: 13000, unit: "Units" },
  { id: "inv6", name: "Emergency Tents", category: "Shelter", total: 9500, deployed: 7800, available: 1700, unit: "Units" },
  { id: "inv7", name: "Generators (5kW)", category: "Equipment", total: 340, deployed: 280, available: 60, unit: "Units" },
  { id: "inv8", name: "Satellite Phones", category: "Communication", total: 620, deployed: 450, available: 170, unit: "Units" },
];

export const mockRiskScores = [
  { region: "Odisha Coast", score: 92, level: "Critical", type: "Cyclone", state: "Odisha" },
  { region: "Assam Valley", score: 88, level: "Critical", type: "Flood", state: "Assam" },
  { region: "Mumbai Metro", score: 74, level: "High", type: "Heavy Rainfall", state: "Maharashtra" },
  { region: "Reasi, J&K", score: 61, level: "High", type: "Earthquake", state: "J&K" },
  { region: "Andaman Coast", score: 55, level: "Medium", type: "Tsunami", state: "A&N Islands" },
  { region: "Bihar Plains", score: 71, level: "High", type: "Flood", state: "Bihar" },
  { region: "Kerala Highlands", score: 48, level: "Medium", type: "Landslide", state: "Kerala" },
  { region: "Gujarat Coast", score: 34, level: "Low", type: "Cyclone", state: "Gujarat" },
];

export const mockPopulationImpactData = [
  { state: "Assam", affected: 320000, evacuated: 185000 },
  { state: "Odisha", affected: 410000, evacuated: 230000 },
  { state: "Bihar", affected: 280000, evacuated: 120000 },
  { state: "Maharashtra", affected: 190000, evacuated: 85000 },
  { state: "A&N", affected: 40000, evacuated: 22000 },
];

export const mockReports = [
  { id: "r1", title: "Cyclone DANA - Situation Report #12", type: "Disaster", disaster: "Cyclone", date: "2026-06-11", status: "Final", size: "2.4 MB" },
  { id: "r2", title: "Assam Flood Relief - Resource Audit", type: "Resource", disaster: "Flood", date: "2026-06-10", status: "Final", size: "1.8 MB" },
  { id: "r3", title: "National Risk Assessment - Q2 2026", type: "Risk", disaster: "All", date: "2026-06-09", status: "Draft", size: "4.1 MB" },
  { id: "r4", title: "Bihar Flood - NDRF Deployment Report", type: "Disaster", disaster: "Flood", date: "2026-06-08", status: "Final", size: "3.2 MB" },
  { id: "r5", title: "Earthquake Preparedness - J&K Review", type: "Risk", disaster: "Earthquake", date: "2026-06-07", status: "Final", size: "1.5 MB" },
];

export const mockSafetyGuidelines = [
  {
    disaster: "Flood",
    icon: "droplets",
    dos: ["Move to higher ground immediately", "Store drinking water", "Follow evacuation orders", "Keep emergency contacts ready"],
    donts: ["Do not walk in floodwater", "Do not use electrical equipment", "Do not ignore warnings"]
  },
  {
    disaster: "Earthquake",
    icon: "zap",
    dos: ["Drop, Cover, Hold On", "Stay indoors away from windows", "Move to open space if outdoors"],
    donts: ["Do not use elevators", "Do not run outside during shaking", "Do not light candles or matches"]
  },
  {
    disaster: "Cyclone",
    icon: "wind",
    dos: ["Evacuate to cyclone shelter", "Secure loose objects outdoors", "Stay indoors during landfall"],
    donts: ["Do not go near the coast", "Do not venture out in the 'eye'", "Do not use mobile phones outdoors"]
  },
  {
    disaster: "Tsunami",
    icon: "waves",
    dos: ["Move inland and to high ground immediately", "Follow official evacuation routes", "Stay away for 24+ hours"],
    donts: ["Do not go to the coast to watch waves", "Do not return until authorities clear", "Do not ignore sirens"]
  },
];

export const mockEvacuationRoutes = [
  { id: "ev1", name: "Mumbai Central → Andheri Sports Complex", distance: "2.4 km", time: "30 min", mode: "Walking", status: "Safe" },
  { id: "ev2", name: "Bandra → BKC Relief Hub", distance: "1.8 km", time: "20 min", mode: "Walking", status: "Safe" },
  { id: "ev3", name: "Dharavi → Sion Hospital", distance: "3.2 km", time: "45 min", mode: "Walking", status: "Caution" },
  { id: "ev4", name: "Kurla → LBS Hospital", distance: "0.9 km", time: "12 min", mode: "Walking", status: "Safe" },
];
