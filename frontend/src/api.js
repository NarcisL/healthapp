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
export async function register(username, password, confirm_password) {
  const res = await fetch(`${BASE}/auth/register`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ username, password, confirm_password }),
  });
  if (!res.ok) {
    let msg = "Registration failed";
    try { const b = await res.json(); if (b.detail) msg = b.detail; } catch {}
    throw new Error(msg);
  }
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

export async function getRecipe(id) {
  const res = await fetch(`${BASE}/recipes/${id}`, { headers: authHeader() });
  if (!res.ok) throw new Error("Failed to load recipe");
  return res.json();
}

// ---------- recipe admin (admin only) ----------
export async function createRecipe(payload) {
  const res = await fetch(`${BASE}/recipes`, { method: "POST", headers: jsonHeaders(), body: JSON.stringify(payload) });
  if (!res.ok) throw new Error("Create failed");
  return res.json();
}
export async function updateRecipe(id, payload) {
  const res = await fetch(`${BASE}/recipes/${id}`, { method: "PUT", headers: jsonHeaders(), body: JSON.stringify(payload) });
  if (!res.ok) throw new Error("Update failed");
  return res.json();
}
export async function deleteRecipe(id) {
  const res = await fetch(`${BASE}/recipes/${id}`, { method: "DELETE", headers: jsonHeaders() });
  if (!res.ok) throw new Error("Delete failed");
  return res.json();
}

// ---------- conditions ----------
export async function updateConditions(conditions) {
  const res = await fetch(`${BASE}/users/me/conditions`, {
    method: "PATCH",
    headers: jsonHeaders(),
    body: JSON.stringify({ conditions }),
  });
  if (!res.ok) throw new Error("Failed to update conditions");
  return res.json();
}

// ---------- workouts ----------
export async function logWorkout(payload) {
  const res = await fetch(`${BASE}/workouts`, { method: "POST", headers: jsonHeaders(), body: JSON.stringify(payload) });
  if (!res.ok) throw new Error("Log failed");
  return res.json();
}
export async function getWorkouts(date) {
  const qs = date ? `?date=${date}` : "";
  const res = await fetch(`${BASE}/workouts${qs}`, { headers: authHeader() });
  if (!res.ok) throw new Error("Load failed");
  return res.json();
}
export async function getWorkoutSession(id) {
  const res = await fetch(`${BASE}/workouts/${id}`, { headers: authHeader() });
  if (!res.ok) throw new Error("Failed to load session");
  return res.json();
}
export async function renameWorkout(id, name) {
  const res = await fetch(`${BASE}/workouts/${id}`, { method: "PATCH",
    headers: jsonHeaders(), body: JSON.stringify({ name }) });
  if (!res.ok) throw new Error("Rename failed");
  return res.json();
}
export async function setUnit(unit_pref) {
  const res = await fetch(`${BASE}/users/me/unit`, { method: "PATCH",
    headers: jsonHeaders(), body: JSON.stringify({ unit_pref }) });
  if (!res.ok) throw new Error("Unit update failed");
  return res.json();
}

// ---------- calories ----------
export async function logCalories(payload) {
  const res = await fetch(`${BASE}/calories`, { method: "POST", headers: jsonHeaders(), body: JSON.stringify(payload) });
  if (!res.ok) throw new Error("Log failed");
  return res.json();
}
export async function getCalories(days = 7) {
  const res = await fetch(`${BASE}/calories?days=${days}`, { headers: authHeader() });
  if (!res.ok) throw new Error("Load failed");
  return res.json();
}
export async function getBudget() {
  const res = await fetch(`${BASE}/calories/budget`, { headers: authHeader() });
  if (!res.ok) throw new Error("Load failed");
  return res.json();
}
