export default function StepAge({ value, onChange, onNext, onBack }) {
  return (
    <>
      <h1>How old are you?</h1>
      <p className="sub">In years.</p>
      <input className="input" type="number" placeholder="30" value={value}
        onChange={(e) => onChange(e.target.value)} />
      <button className="btn" disabled={!value} onClick={onNext}>Continue</button>
      <button className="btn ghost" onClick={onBack}>Back</button>
    </>
  );
}
