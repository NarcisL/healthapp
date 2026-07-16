const GOAL_LABEL = {
  lose_weight: "Lose weight", gain_muscle: "Build muscle",
  body_recomp: "Body recomp", maintain: "Maintain",
};
export default function StepLoading({ form, onSubmit, onBack, error }) {
  return (
    <>
      <h1>Ready?</h1>
      <p className="sub">
        {form.name}, {form.gender}, {form.age}y · {form.height_cm}cm · {form.weight_kg}kg
        <br />Goal: {GOAL_LABEL[form.goal]}
      </p>
      {error && <p style={{ color: "red" }}>{error}</p>}
      <button className="btn" onClick={onSubmit}>Calculate my plan</button>
      <button className="btn ghost" onClick={onBack}>Back</button>
    </>
  );
}
