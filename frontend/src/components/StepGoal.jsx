const GOALS = [
  ["lose_weight", "Lose weight", "blue"],
  ["gain_muscle", "Build muscle", "purple"],
  ["body_recomp", "Body recomp", "green"],
  ["maintain", "Maintain", "ghost"],
];
export default function StepGoal({ value, onChange, onNext, onBack }) {
  return (
    <>
      <h1>What's your goal?</h1>
      <p className="sub">We'll tune calories & macros.</p>
      <div className="choice-grid">
        {GOALS.map(([v, label, color]) => (
          <div key={v} className={`choice ${value === v ? "selected" : ""}`}
            onClick={() => onChange(v)}>{label}</div>
        ))}
      </div>
      <button className={`btn ${GOALS.find(g => g[0] === value)?.[2] || ""}`}
        disabled={!value} onClick={onNext}>See my plan</button>
      <button className="btn ghost" onClick={onBack}>Back</button>
    </>
  );
}
