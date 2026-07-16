export default function StepName({ value, onChange, onNext }) {
  return (
    <>
      <h1>Hey, what's your name?</h1>
      <p className="sub">We'll personalize your plan.</p>
      <input className="input" placeholder="Your name" value={value}
        onChange={(e) => onChange(e.target.value)} />
      <button className="btn" disabled={!value.trim()} onClick={onNext}>Continue</button>
    </>
  );
}
