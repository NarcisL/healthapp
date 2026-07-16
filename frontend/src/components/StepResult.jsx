export default function StepResult({ result, onRestart, onViewProfile }) {
  const total = result.protein_g * 4 + result.carbs_g * 4 + result.fat_g * 9;
  const pPct = Math.round((result.protein_g * 4 / total) * 100);
  const cPct = Math.round((result.carbs_g * 4 / total) * 100);
  const fPct = Math.round((result.fat_g * 9 / total) * 100);
  return (
    <>
      <h1>Your daily plan, {result.name}!</h1>
      <div className="calorie-hero">{Math.round(result.target_calories)}</div>
      <p className="sub">calories per day</p>

      <div className="macro">
        <div className="label"><span>🥩 Protein</span><span>{Math.round(result.protein_g)} g · {pPct}%</span></div>
        <div className="bar protein"><div style={{ width: `${pPct}%` }} /></div>
      </div>
      <div className="macro">
        <div className="label"><span>🍚 Carbs</span><span>{Math.round(result.carbs_g)} g · {cPct}%</span></div>
        <div className="bar carbs"><div style={{ width: `${cPct}%` }} /></div>
      </div>
      <div className="macro">
        <div className="label"><span>🥑 Fat</span><span>{Math.round(result.fat_g)} g · {fPct}%</span></div>
        <div className="bar fat"><div style={{ width: `${fPct}%` }} /></div>
      </div>

      <p className="sub" style={{ marginTop: 16 }}>
        BMR {Math.round(result.bmr)} · TDEE {Math.round(result.tdee)}
      </p>
      <button className="btn" onClick={onViewProfile}>View profile &amp; progress</button>
      <button className="btn ghost" onClick={onRestart}>Start over</button>
    </>
  );
}
