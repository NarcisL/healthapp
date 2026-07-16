export default function StepWeight({ value, onChange, onNext, onBack }) {
  return (
    <>
      <h1>Your weight?</h1>
      <p className="sub">In kilograms (kg).</p>
      <input className="input" type="number" placeholder="80" value={value}
        onChange={(e) => onChange(e.target.value)} />
      <button className="btn" disabled={!value} onClick={onNext}>Continue</button>
      <button className="btn ghost" onClick={onBack}>Back</button>
    </>
  );
}
