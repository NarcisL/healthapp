import { useEffect, useState } from "react";
import { logWorkout, getWorkouts, getWorkoutSession, renameWorkout, setUnit, getMe } from "../api";

const KG_PER_LB = 2.20462;
const toKg = (v, unit) => (unit === "lbs" ? Number(v) / KG_PER_LB : Number(v));
const fromKg = (v, unit) => (unit === "lbs" ? Number(v) * KG_PER_LB : Number(v));

function todayISO() {
  return new Date().toISOString().slice(0, 10);
}

export default function WorkoutTab() {
  const [date, setDate] = useState(todayISO());
  const [exercises, setExercises] = useState([]); // [{name, sets:[{reps,weight_kg}]}]
  const [curName, setCurName] = useState("");
  const [curReps, setCurReps] = useState(10);
  const [curWeight, setCurWeight] = useState(0);
  const [curSets, setCurSets] = useState([]);
  const [sessions, setSessions] = useState([]);
  const [sessionName, setSessionName] = useState("");
  const [unit, setUnitState] = useState("kg");
  const [error, setError] = useState("");
  const [msg, setMsg] = useState("");

  useEffect(() => {
    getMe().then((m) => { if (m.unit_pref) setUnitState(m.unit_pref); }).catch(() => {});
  }, []);

  const load = async () => {
    try { setSessions(await getWorkouts(date)); }
    catch (e) { setError(e.message); }
  };
  useEffect(() => { load(); }, [date]);

  const addSetToExercise = () => {
    if (!(Number(curReps) >= 1)) { setError("Reps must be at least 1"); return; }
    setCurSets([...curSets, { reps: Number(curReps), weight_kg: toKg(curWeight, unit) }]);
    setCurWeight(0);
  };

  const addExercise = () => {
    if (!curName.trim()) { setError("Enter an exercise name"); return; }
    if (curSets.length === 0) { setError("Add at least one set to this exercise"); return; }
    setExercises([...exercises, { name: curName.trim(), sets: curSets }]);
    setCurName(""); setCurSets([]);
  };

  const removeExercise = (idx) => setExercises(exercises.filter((_, i) => i !== idx));

  const submitSession = async (e) => {
    e.preventDefault();
    setError(""); setMsg("");
    if (exercises.length === 0) { setError("Add at least one exercise before logging"); return; }
    try {
      await logWorkout({ date, name: sessionName, exercises });
      setExercises([]); setSessionName(""); setMsg("Workout logged");
      await load();
    } catch (e) { setError(e.message); }
  };

  const changeUnit = async (u) => {
    setUnitState(u);
    try { await setUnit(u); } catch {}
  };

  const loadTemplate = async (id) => {
    if (!id) return;
    try {
      const tpl = await getWorkoutSession(Number(id));
      setExercises(tpl.exercises.map((ex) => ({
        name: ex.name,
        sets: ex.sets.map((st) => ({ reps: st.reps, weight_kg: st.weight_kg })),
      })));
      setSessionName(tpl.name || "");
      setMsg("Template loaded — adjust sets/reps/weight, then log");
    } catch (e) { setError(e.message); }
  };

  const doRename = async (s) => {
    const name = prompt("Rename this workout to:", s.name || "");
    if (name === null) return;
    try { await renameWorkout(s.id, name); await load(); }
    catch (e) { setError(e.message); }
  };

  return (
    <div>
      <h1>Workout</h1>
      {error && <p style={{ color: "red" }}>{error}</p>}
      {msg && <p className="sub">{msg}</p>}

      <form onSubmit={submitSession}>
        <input className="input" type="date" value={date} onChange={(e) => setDate(e.target.value)} />

        <div className="filters" style={{ alignItems: "center" }}>
          <span>Units:</span>
          <select value={unit} onChange={(e) => changeUnit(e.target.value)}>
            <option value="kg">kg</option>
            <option value="lbs">lbs</option>
          </select>
        </div>

        <input className="input" placeholder="Workout name (optional)" value={sessionName}
          onChange={(e) => setSessionName(e.target.value)} />

        <h3 style={{ marginTop: 16 }}>Add exercise</h3>
        <input className="input" placeholder="Exercise name" value={curName}
          onChange={(e) => setCurName(e.target.value)} />
        <div className="filters">
          <input className="input" type="number" placeholder="Reps" value={curReps}
            onChange={(e) => setCurReps(e.target.value)} />
          <input className="input" type="number" placeholder={`Weight (${unit})`} value={curWeight}
            onChange={(e) => setCurWeight(e.target.value)} />
          <button type="button" className="btn small blue" onClick={addSetToExercise}>Add set</button>
        </div>
        {curSets.length > 0 && (
          <div className="history">
            {curSets.map((s, i) => (
              <div key={i} className="history-row">
                <span>Set {i + 1}</span>
                <span>{s.reps} reps</span>
                <span>{Math.round(fromKg(s.weight_kg, unit) * 10) / 10} {unit}</span>
              </div>
            ))}
          </div>
        )}
        <button type="button" className="btn ghost" onClick={addExercise}>Add exercise to session</button>

        <h3 style={{ marginTop: 16 }}>This session</h3>
        {exercises.length === 0 && <p className="sub">No exercises added yet.</p>}
        {exercises.map((ex, i) => (
          <div key={i} className="recipe-card" style={{ padding: 12 }}>
            <strong>{ex.name}</strong>
            <span className="sub"> — {ex.sets.length} set(s)</span>
            <div className="tags">
              {ex.sets.map((s, j) => (
                <span key={j} className="tag">{s.reps} reps · {Math.round(fromKg(s.weight_kg, unit) * 10) / 10} {unit}</span>
              ))}
            </div>
            <button type="button" className="btn ghost small" onClick={() => removeExercise(i)}>Remove</button>
          </div>
        ))}

        <button className="btn" type="submit">Log entire workout</button>
      </form>

      <h1 style={{ fontSize: 20, marginTop: 24 }}>Logged sessions ({date})</h1>
      {sessions.length === 0 && <p className="sub">Nothing logged for this day.</p>}
      {sessions.length > 0 && (
        <div style={{ marginBottom: 12 }}>
          <label className="sub">Load a previous workout as a template:{" "}
            <select onChange={(e) => { loadTemplate(e.target.value); e.target.value = ""; }}>
              <option value="">Choose…</option>
              {sessions.map((s) => (
                <option key={s.id} value={s.id}>{s.name || "Workout"} ({s.date})</option>
              ))}
            </select>
          </label>
        </div>
      )}
      {sessions.map((s) => (
        <div key={s.id} className="recipe-card" style={{ padding: 12 }}>
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
            <strong>{s.name || "Workout"}</strong>
            <button type="button" className="btn ghost small" onClick={() => doRename(s)}>Rename</button>
          </div>
          {s.exercises.map((ex) => (
            <div key={ex.id} style={{ marginBottom: 6 }}>
              <strong>{ex.name}</strong>
              <span className="sub"> — {ex.sets.map((st) => `${st.reps}r × ${Math.round(fromKg(st.weight_kg, unit) * 10) / 10}${unit}`).join(", ")}</span>
            </div>
          ))}
        </div>
      ))}
    </div>
  );
}
