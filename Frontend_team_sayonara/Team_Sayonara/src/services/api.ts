const BASE_URL = "http://localhost:8000"

const getToken = () => localStorage.getItem("token")

const headers = () => ({
  "Content-Type": "application/json",
  ...(getToken() && { Authorization: `Bearer ${getToken()}` })
})

// Auth
export const loginUser = async (email: string, password: string) => {
  const res = await fetch(`${BASE_URL}/api/auth/login`, {
    method: "POST",
    headers: headers(),
    body: JSON.stringify({ email, password })
  })
  if (!res.ok) throw new Error("Login failed")
  return res.json()
}

export const signupUser = async (email: string, password: string, role: string) => {
  const res = await fetch(`${BASE_URL}/api/auth/signup`, {
    method: "POST",
    headers: headers(),
    body: JSON.stringify({ email, password, role })
  })
  if (!res.ok) throw new Error("Signup failed")
  return res.json()
}

// Dashboard
export const getDashboard = async () => {
  const res = await fetch(`${BASE_URL}/api/dashboard/`, { headers: headers() })
  if (!res.ok) throw new Error("Dashboard fetch failed")
  return res.json()
}

export const getDisasters = async () => {
  const res = await fetch(`${BASE_URL}/api/dashboard/disasters`, { headers: headers() })
  if (!res.ok) throw new Error("Disasters fetch failed")
  return res.json()
}

export const getReports = async () => {
  const res = await fetch(`${BASE_URL}/api/dashboard/reports`, { headers: headers() })
  if (!res.ok) throw new Error("Reports fetch failed")
  return res.json()
}

// Alerts
export const getAlerts = async () => {
  const res = await fetch(`${BASE_URL}/api/alerts/`, { headers: headers() })
  if (!res.ok) throw new Error("Alerts fetch failed")
  return res.json()
}

export const sendAlert = async (data: object) => {
  const res = await fetch(`${BASE_URL}/api/alerts/send-alert`, {
    method: "POST",
    headers: headers(),
    body: JSON.stringify(data)
  })
  if (!res.ok) throw new Error("Send alert failed")
  return res.json()
}

// Disaster Analysis
export const analyzeFlood = async (data: object) => {
  const res = await fetch(`${BASE_URL}/api/disasters/analyze-flood`, {
    method: "POST",
    headers: headers(),
    body: JSON.stringify(data)
  })
  if (!res.ok) throw new Error("Flood analysis failed")
  return res.json()
}

export const analyzeEarthquake = async (data: object) => {
  const res = await fetch(`${BASE_URL}/api/disasters/analyze-earthquake`, {
    method: "POST",
    headers: headers(),
    body: JSON.stringify(data)
  })
  if (!res.ok) throw new Error("Earthquake analysis failed")
  return res.json()
}

export const analyzeTyphoon = async (data: object) => {
  const res = await fetch(`${BASE_URL}/api/disasters/analyze-typhoon`, {
    method: "POST",
    headers: headers(),
    body: JSON.stringify(data)
  })
  if (!res.ok) throw new Error("Typhoon analysis failed")
  return res.json()
}
// ML Predictions
export const predictEarthquakeRisk = async (lat: number, lon: number, depth: number = 10, mag: number = 5) => {
  const res = await fetch(`${BASE_URL}/api/predict/earthquake-risk?lat=${lat}&lon=${lon}&depth=${depth}&mag=${mag}`, {
    method: "POST",
    headers: headers()
  })
  if (!res.ok) throw new Error("Earthquake prediction failed")
  return res.json()
}

export const predictEscapeRoute = async (data: object) => {
  const res = await fetch(`${BASE_URL}/api/predict/escape-route`, {
    method: "POST",
    headers: headers(),
    body: JSON.stringify(data)
  })
  if (!res.ok) throw new Error("Escape route prediction failed")
  return res.json()
}