import { useState } from "react";
import ProgressBar from "./components/ProgressBar";
import StepName from "./components/StepName";
import StepGender from "./components/StepGender";
import StepAge from "./components/StepAge";
import StepHeight from "./components/StepHeight";
import StepWeight from "./components/StepWeight";
import StepGoal from "./components/StepGoal";
import StepLoading from "./components/StepLoading";
import StepResult from "./components/StepResult";
import { calculateProfile } from "./api";

const TOTAL = 7;

export default function App() {
  const [step, setStep] = useState(0);
  const [form, setForm] = useState({ name: "", gender: "", age: "", height_cm: "", weight_kg: "", goal: "" });
  const [result, setResult] = useState(null);
  const [error, setError] = useState("");

  const update = (k, v) => setForm((f) => ({ ...f, [k]: v }));
  const next = () => setStep((s) => s + 1);
  const back = () => setStep((s) => Math.max(0, s - 1));

  const submit = async () => {
    setError("");
    setStep(7); // loading
    try {
      const payload = {
        ...form,
        age: Number(form.age),
        height_cm: Number(form.height_cm),
        weight_kg: Number(form.weight_kg),
      };
      const res = await calculateProfile(payload);
      setResult(res);
      setStep(8);
    } catch (e) {
      setError(e.message);
      setStep(6);
    }
  };

  const restart = () => {
    setForm({ name: "", gender: "", age: "", height_cm: "", weight_kg: "", goal: "" });
    setResult(null); setStep(0);
  };

  return (
    <div className="app">
      <div className="card">
        {step < 7 && <ProgressBar current={step} total={TOTAL} />}
        {step === 0 && <StepName value={form.name} onChange={(v) => update("name", v)} onNext={next} />}
        {step === 1 && <StepGender value={form.gender} onChange={(v) => update("gender", v)} onNext={next} onBack={back} />}
        {step === 2 && <StepAge value={form.age} onChange={(v) => update("age", v)} onNext={next} onBack={back} />}
        {step === 3 && <StepHeight value={form.height_cm} onChange={(v) => update("height_cm", v)} onNext={next} onBack={back} />}
        {step === 4 && <StepWeight value={form.weight_kg} onChange={(v) => update("weight_kg", v)} onNext={next} onBack={back} />}
        {step === 5 && <StepGoal value={form.goal} onChange={(v) => update("goal", v)} onNext={next} onBack={back} />}
        {step === 6 && (
          <StepLoading form={form} onSubmit={submit} onBack={back} error={error} />
        )}
        {step === 7 && <div className="sub">Crunching your numbers…</div>}
        {step === 8 && result && <StepResult result={result} onRestart={restart} />}
      </div>
    </div>
  );
}
