const LEVELS = [
  ["sedentary", "Sedentary", "ghost"],
  ["light", "Lightly active", "blue"],
  ["moderate", "Moderately active", "green"],
  ["active", "Very active", "purple"],
  ["very_active", "Athlete", "blue"],
];
export default function StepActivity({ value, onChange, onNext, onBack }) {
  return (
    <>
      <h1>How active are you?</h1>
      <p className="sub">We'll adjust for daily movement.</p>
      <div className="choice-grid">
        {LEVELS.map(([v, label, color]) => (
          <div key={v} className={`choice ${value === v ? "selected" : ""}`}
            onClick={() => onChange(v)}>{label}</div>
        ))}
      </div>
      <button className={`btn ${LEVELS.find(l => l[0] === value)?.[2] || ""}`}
        disabled={!value} onClick={onNext}>Continue</button>
      <button className="btn ghost" onClick={onBack}>Back</button>
    </>
  );
}
