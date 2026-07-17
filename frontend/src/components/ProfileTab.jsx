import { useEffect, useState } from "react";
import { getLatestProfile, getHistory, postSnapshot, getMe, updateAllergies, updateConditions } from "../api";

const AVAILABLE_CONDITIONS = ["diabetes", "hypertension"];

export default function ProfileTab() {
  const [profile, setProfile] = useState(null);
  const [history, setHistory] = useState([]);
  const [height, setHeight] = useState("");
  const [weight, setWeight] = useState("");
  const [allergies, setAllergies] = useState("");
  const [conditions, setConditions] = useState([]);
  const [savedMsg, setSavedMsg] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);

  const load = async () => {
    setLoading(true);
    try {
      const [p, h, me] = await Promise.all([getLatestProfile(), getHistory(), getMe()]);
      setProfile(p);
      setHistory(h);
      if (p) { setHeight(String(p.height_cm)); setWeight(String(p.weight_kg)); }
      if (me) {
        setAllergies((me.allergies || []).join(", "));
        setConditions(me.conditions || []);
      }
    } catch (e) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { load(); }, []);

  const save = async () => {
    setError("");
    try {
      await postSnapshot({ height_cm: Number(height), weight_kg: Number(weight) });
      await load();
    } catch (e) {
      setError(e.message);
    }
  };

  const saveAllergies = async () => {
    setError("");
    try {
      const list = allergies.split(",").map((s) => s.trim()).filter(Boolean);
      await updateAllergies(list);
      setSavedMsg("Saved");
      setTimeout(() => setSavedMsg(""), 1500);
    } catch (e) {
      setError(e.message);
    }
  };

  const saveConditions = async () => {
    setError("");
    try {
      await updateConditions(conditions);
      setSavedMsg("Saved");
      setTimeout(() => setSavedMsg(""), 1500);
    } catch (e) {
      setError(e.message);
    }
  };

  const toggleCondition = (c) => {
    setConditions((prev) =>
      prev.includes(c) ? prev.filter((x) => x !== c) : [...prev, c]);
  };

  if (loading) return <div className="sub">Loading…</div>;
  if (!profile) return (
    <div>
      <h1>Your profile</h1>
      <p className="sub">Create your plan in the Calculator tab first.</p>
    </div>
  );

  const first = history[0];
  const weightChange = first ? (profile.weight_kg - first.weight_kg) : 0;

  return (
    <div>
      <h1>{profile.name}'s profile</h1>
      <p className="sub">Current daily target</p>
      <div className="calorie-hero">{Math.round(profile.target_calories)}</div>
      <p className="sub">calories/day · BMR {Math.round(profile.bmr)} · TDEE {Math.round(profile.tdee)}</p>

      <div className="macro">
        <div className="label"><span>🥩 Protein</span><span>{Math.round(profile.protein_g)} g</span></div>
      </div>
      <div className="macro">
        <div className="label"><span>🍚 Carbs</span><span>{Math.round(profile.carbs_g)} g</span></div>
      </div>
      <div className="macro">
        <div className="label"><span>🥑 Fat</span><span>{Math.round(profile.fat_g)} g</span></div>
      </div>

      <h1 style={{ fontSize: 20, marginTop: 24 }}>Update measurements</h1>
      <input className="input" type="number" placeholder="Height (cm)" value={height}
        onChange={(e) => setHeight(e.target.value)} />
      <input className="input" type="number" placeholder="Weight (kg)" value={weight}
        onChange={(e) => setWeight(e.target.value)} />
      <button className="btn" onClick={save}>Save &amp; recalculate</button>

      <h1 style={{ fontSize: 20, marginTop: 24 }}>Allergies</h1>
      <input className="input" placeholder="e.g. nuts, dairy, fish" value={allergies}
        onChange={(e) => setAllergies(e.target.value)} />
      <button className="btn" onClick={saveAllergies}>Save allergies</button>
      {savedMsg && <span className="sub"> {savedMsg}</span>}

      <h1 style={{ fontSize: 20, marginTop: 24 }}>Medical conditions</h1>
      <p className="sub">Hides recipes that conflict with your condition (e.g. diabetes → sugary foods).</p>
      <div className="filters">
        {AVAILABLE_CONDITIONS.map((c) => (
          <label key={c} style={{ display: "inline-flex", alignItems: "center", marginRight: 12 }}>
            <input type="checkbox" checked={conditions.includes(c)} onChange={() => toggleCondition(c)} /> {c}
          </label>
        ))}
      </div>
      <button className="btn" onClick={saveConditions}>Save conditions</button>

      <h1 style={{ fontSize: 20, marginTop: 24 }}>Progress</h1>
      {weightChange !== 0 && (
        <p className="sub">
          {weightChange > 0 ? "+" : ""}{weightChange.toFixed(1)} kg since first entry
        </p>
      )}
      <div className="history">
        {history.slice().reverse().map((h) => (
          <div key={h.id} className="history-row">
            <span>{new Date(h.created_at).toLocaleDateString()}</span>
            <span>{h.weight_kg} kg</span>
            <span>{Math.round(h.target_calories)} kcal</span>
          </div>
        ))}
      </div>
      {error && <p style={{ color: "red" }}>{error}</p>}
    </div>
  );
}
