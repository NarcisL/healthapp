export default function StepGender({ value, onChange, onNext, onBack }) {
  const opts = [["male", "Male"], ["female", "Female"]];
  return (
    <>
      <h1>Choose your gender</h1>
      <p className="sub">Used for the calorie formula.</p>
      <div className="choice-grid">
        {opts.map(([v, label]) => (
          <div key={v} className={`choice ${value === v ? "selected" : ""}`}
            onClick={() => onChange(v)}>{label}</div>
        ))}
      </div>
      <button className="btn" disabled={!value} onClick={onNext}>Continue</button>
      <button className="btn ghost" onClick={onBack}>Back</button>
    </>
  );
}
