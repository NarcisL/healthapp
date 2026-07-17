import { useEffect, useState } from "react";
import { logCalories, getCalories, getBudget } from "../api";

function todayISO() {
  return new Date().toISOString().slice(0, 10);
}

export default function CalorieTab() {
  const [kcal, setKcal] = useState("");
  const [protein, setProtein] = useState("");
  const [carbs, setCarbs] = useState("");
  const [fat, setFat] = useState("");
  const [budget, setBudget] = useState(null);
  const [history, setHistory] = useState([]);
  const [error, setError] = useState("");
  const [msg, setMsg] = useState("");

  const load = async () => {
    try {
      const [b, h] = await Promise.all([getBudget(), getCalories(7)]);
      setBudget(b);
      setHistory(h);
    } catch (e) { setError(e.message); }
  };
  useEffect(() => { load(); }, []);

  const save = async (e) => {
    e.preventDefault();
    setError(""); setMsg("");
    const val = Number(kcal);
    if (!(val >= 0)) { setError("Enter a valid kcal amount"); return; }
    try {
      await logCalories({
        date: todayISO(),
        kcal: val,
        protein_g: Number(protein) || 0,
        carbs_g: Number(carbs) || 0,
        fat_g: Number(fat) || 0,
      });
      setKcal(""); setProtein(""); setCarbs(""); setFat("");
      setMsg("Saved");
      await load();
    } catch (e) { setError(e.message); }
  };

  const maxForBars = Math.max(
    ...history.map((c) => c.kcal || 0),
    budget ? budget.rolling_target : 0,
    1,
  );

  const macroStr = (c) =>
    `${c.protein_g ? Math.round(c.protein_g) : 0}P / ${c.carbs_g ? Math.round(c.carbs_g) : 0}C / ${c.fat_g ? Math.round(c.fat_g) : 0}F`;

  return (
    <div>
      <h1>Calories</h1>
      {error && <p style={{ color: "red" }}>{error}</p>}
      {msg && <p className="sub">{msg}</p>}

      {budget && (
        <div style={{ margin: "12px 0" }}>
          <div className="sub">Base target: {Math.round(budget.base_target)} kcal</div>
          <div className="calorie-hero">{Math.round(budget.rolling_target)}</div>
          <div className="sub">rolling daily target</div>
          <div className="sub">
            Today: {Math.round(budget.today_kcal)} kcal ·{" "}
            <strong style={{ color: budget.remaining >= 0 ? "#2a9d8f" : "#e63946" }}>
              {budget.remaining >= 0 ? "remaining " : "over by "}
              {Math.abs(Math.round(budget.remaining))} kcal
            </strong>
          </div>
        </div>
      )}

      <form onSubmit={save}>
        <input className="input" type="number" placeholder="Today's intake (kcal)" value={kcal}
          onChange={(e) => setKcal(e.target.value)} />
        <div className="filters">
          <input className="input" type="number" placeholder="Protein g" value={protein}
            onChange={(e) => setProtein(e.target.value)} />
          <input className="input" type="number" placeholder="Carbs g" value={carbs}
            onChange={(e) => setCarbs(e.target.value)} />
          <input className="input" type="number" placeholder="Fat g" value={fat}
            onChange={(e) => setFat(e.target.value)} />
        </div>
        <button className="btn" type="submit">Log today</button>
      </form>

      <h1 style={{ fontSize: 20, marginTop: 24 }}>Last 7 days</h1>
      {history.length === 0 && <p className="sub">No entries yet.</p>}
      {history.map((c) => (
        <div key={c.id} className="history-row" style={{ alignItems: "center" }}>
          <span style={{ width: 70 }}>{c.date}</span>
          <div style={{ flex: 1, background: "#eee", borderRadius: 4, height: 14, margin: "0 8px" }}>
            <div style={{
              width: `${((c.kcal || 0) / maxForBars) * 100}%`,
              background: "#457b9d", height: 14, borderRadius: 4,
            }} />
          </div>
          <span>{Math.round(c.kcal)} kcal</span>
          <span className="macro-pill" style={{ marginLeft: 8 }}>{macroStr(c)}</span>
        </div>
      ))}
    </div>
  );
}
