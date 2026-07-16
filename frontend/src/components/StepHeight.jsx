export default function StepHeight({ value, onChange, onNext, onBack }) {
  return (
    <>
      <h1>Your height?</h1>
      <p className="sub">In centimeters (cm).</p>
      <input className="input" type="number" placeholder="180" value={value}
        onChange={(e) => onChange(e.target.value)} />
      <button className="btn" disabled={!value} onClick={onNext}>Continue</button>
      <button className="btn ghost" onClick={onBack}>Back</button>
    </>
  );
}
