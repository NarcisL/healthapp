import { useEffect, useState } from "react";
import { logWorkout, getWorkouts } from "../api";

function todayISO() {
  return new Date().toISOString().slice(0, 10);
}

export default function WorkoutTab() {
  const [date, setDate] = useState(todayISO());
  const [exercise, setExercise] = useState("");
  const [sets, setSets] = useState(3);
  const [reps, setReps] = useState(10);
  const [weight, setWeight] = useState(0);
  const [entries, setEntries] = useState([]);
  const [error, setError] = useState("");
  const [msg, setMsg] = useState("");

  const load = async () => {
    try { setEntries(await getWorkouts(date)); }
    catch (e) { setError(e.message); }
  };
  useEffect(() => { load(); }, [date]);

  const add = async (e) => {
    e.preventDefault();
    setError(""); setMsg("");
    if (!exercise.trim()) { setError("Enter an exercise name"); return; }
    try {
      await logWorkout({
        date, exercise: exercise.trim(),
        sets: Number(sets), reps: Number(reps), weight_kg: Number(weight),
      });
      setExercise(""); setMsg("Logged");
      await load();
    } catch (e) { setError(e.message); }
  };

  return (
    <div>
      <h1>Workout</h1>
      {error && <p style={{ color: "red" }}>{error}</p>}
      {msg && <p className="sub">{msg}</p>}

      <form onSubmit={add}>
        <input className="input" type="date" value={date} onChange={(e) => setDate(e.target.value)} />
        <input className="input" placeholder="Exercise" value={exercise}
          onChange={(e) => setExercise(e.target.value)} />
        <div className="filters">
          <input className="input" type="number" placeholder="Sets" value={sets}
            onChange={(e) => setSets(e.target.value)} />
          <input className="input" type="number" placeholder="Reps" value={reps}
            onChange={(e) => setReps(e.target.value)} />
          <input className="input" type="number" placeholder="Weight (kg)" value={weight}
            onChange={(e) => setWeight(e.target.value)} />
        </div>
        <button className="btn" type="submit">Log exercise</button>
      </form>

      <h1 style={{ fontSize: 20, marginTop: 24 }}>Logged ({date})</h1>
      {entries.length === 0 && <p className="sub">Nothing logged for this day.</p>}
      {entries.map((w) => (
        <div key={w.id} className="history-row">
          <span>{w.exercise}</span>
          <span>{w.sets} × {w.reps}</span>
          <span>{w.weight_kg} kg</span>
        </div>
      ))}
    </div>
  );
}
