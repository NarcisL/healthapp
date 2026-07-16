const BASE = "http://localhost:8000";

function token() {
  return localStorage.getItem("token");
}
function authHeader() {
  const t = token();
  return t ? { Authorization: `Bearer ${t}` } : {};
}
function jsonHeaders() {
  return { "Content-Type": "application/json", ...authHeader() };
}

export { token };
export function isLoggedIn() {
  return !!token();
}
export function logout() {
  localStorage.removeItem("token");
}

// ---------- auth ----------
export async function register(username, password) {
  const res = await fetch(`${BASE}/auth/register`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ username, password }),
  });
  if (!res.ok) throw new Error("Registration failed");
  const body = await res.json();
  localStorage.setItem("token", body.access_token);
  return body;
}

export async function login(username, password) {
  const res = await fetch(`${BASE}/auth/login`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ username, password }),
  });
  if (!res.ok) throw new Error("Bad username or password");
  const body = await res.json();
  localStorage.setItem("token", body.access_token);
  return body;
}

// ---------- calculator / profile (now auth-gated) ----------
export async function calculateProfile(payload) {
  const res = await fetch(`${BASE}/calculate`, {
    method: "POST",
    headers: jsonHeaders(),
    body: JSON.stringify(payload),
  });
  if (!res.ok) throw new Error("Calculation failed");
  return res.json();
}

export async function getLatestProfile() {
  const res = await fetch(`${BASE}/profile/latest`, { headers: authHeader() });
  if (res.status === 404) return null;
  if (!res.ok) throw new Error("Failed to load profile");
  return res.json();
}

export async function getHistory() {
  const res = await fetch(`${BASE}/profile/history`, { headers: authHeader() });
  if (!res.ok) throw new Error("Failed to load history");
  return res.json();
}

export async function postSnapshot(payload) {
  const res = await fetch(`${BASE}/profile/snapshot`, {
    method: "POST",
    headers: jsonHeaders(),
    body: JSON.stringify(payload),
  });
  if (!res.ok) throw new Error("Update failed");
  return res.json();
}

// ---------- user / allergies ----------
export async function getMe() {
  const res = await fetch(`${BASE}/users/me`, { headers: authHeader() });
  if (!res.ok) throw new Error("Failed to load user");
  return res.json();
}

export async function updateAllergies(allergies) {
  const res = await fetch(`${BASE}/users/me/allergies`, {
    method: "PATCH",
    headers: jsonHeaders(),
    body: JSON.stringify({ allergies }),
  });
  if (!res.ok) throw new Error("Failed to update allergies");
  return res.json();
}

// ---------- recipes ----------
export async function getRecipes(params = {}) {
  const qs = new URLSearchParams(params).toString();
  const res = await fetch(`${BASE}/recipes?${qs}`, { headers: authHeader() });
  if (!res.ok) throw new Error("Failed to load recipes");
  return res.json();
}

export async function rateRecipe(id, stars) {
  const res = await fetch(`${BASE}/recipes/${id}/rate`, {
    method: "POST",
    headers: jsonHeaders(),
    body: JSON.stringify({ stars }),
  });
  if (!res.ok) throw new Error("Rating failed");
  return res.json();
}
