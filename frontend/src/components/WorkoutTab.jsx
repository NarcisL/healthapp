import { useEffect, useState } from "react";
import { logWorkout, getWorkouts } from "../api";

function todayISO() {
  return new Date().toISOString().slice(0, 10);
}

export default function WorkoutTab() {
  const [date, setDate] = useState(todayISO());
  const [exercises, setExercises] = useState([]); // [{name, sets:[{reps,weight_kg}]}]
  // fields for the exercise currently being built
  const [curName, setCurName] = useState("");
  const [curReps, setCurReps] = useState(10);
  const [curWeight, setCurWeight] = useState(0);
  const [curSets, setCurSets] = useState([]);
  const [sessions, setSessions] = useState([]);
  const [error, setError] = useState("");
  const [msg, setMsg] = useState("");

  const load = async () => {
    try { setSessions(await getWorkouts(date)); }
    catch (e) { setError(e.message); }
  };
  useEffect(() => { load(); }, [date]);

  const addSetToExercise = () => {
    if (!(Number(curReps) >= 1)) { setError("Reps must be at least 1"); return; }
    setCurSets([...curSets, { reps: Number(curReps), weight_kg: Number(curWeight) }]);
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
      await logWorkout({ date, exercises });
      setExercises([]); setMsg("Workout logged");
      await load();
    } catch (e) { setError(e.message); }
  };

  return (
    <div>
      <h1>Workout</h1>
      {error && <p style={{ color: "red" }}>{error}</p>}
      {msg && <p className="sub">{msg}</p>}

      <form onSubmit={submitSession}>
        <input className="input" type="date" value={date} onChange={(e) => setDate(e.target.value)} />

        <h3 style={{ marginTop: 16 }}>Add exercise</h3>
        <input className="input" placeholder="Exercise name" value={curName}
          onChange={(e) => setCurName(e.target.value)} />
        <div className="filters">
          <input className="input" type="number" placeholder="Reps" value={curReps}
            onChange={(e) => setCurReps(e.target.value)} />
          <input className="input" type="number" placeholder="Weight (kg)" value={curWeight}
            onChange={(e) => setCurWeight(e.target.value)} />
          <button type="button" className="btn small blue" onClick={addSetToExercise}>Add set</button>
        </div>
        {curSets.length > 0 && (
          <div className="history">
            {curSets.map((s, i) => (
              <div key={i} className="history-row">
                <span>Set {i + 1}</span>
                <span>{s.reps} reps</span>
                <span>{s.weight_kg} kg</span>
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
                <span key={j} className="tag">{s.reps}×{s.weight_kg}kg</span>
              ))}
            </div>
            <button type="button" className="btn ghost small" onClick={() => removeExercise(i)}>Remove</button>
          </div>
        ))}

        <button className="btn" type="submit">Log entire workout</button>
      </form>

      <h1 style={{ fontSize: 20, marginTop: 24 }}>Logged sessions ({date})</h1>
      {sessions.length === 0 && <p className="sub">Nothing logged for this day.</p>}
      {sessions.map((s) => (
        <div key={s.id} className="recipe-card" style={{ padding: 12 }}>
          {s.exercises.map((ex) => (
            <div key={ex.id} style={{ marginBottom: 6 }}>
              <strong>{ex.name}</strong>
              <span className="sub"> — {ex.sets.map((st) => `${st.reps}×${st.weight_kg}`).join(", ")}</span>
            </div>
          ))}
        </div>
      ))}
    </div>
  );
}
