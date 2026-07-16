const BASE = "http://localhost:8000";
export async function calculateProfile(payload) {
  const res = await fetch(`${BASE}/calculate`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  if (!res.ok) throw new Error("Calculation failed");
  return res.json();
}
