import { useState, useEffect } from "react";
import ProgressBar from "./components/ProgressBar";
import StepName from "./components/StepName";
import StepGender from "./components/StepGender";
import StepAge from "./components/StepAge";
import StepHeight from "./components/StepHeight";
import StepWeight from "./components/StepWeight";
import StepActivity from "./components/StepActivity";
import StepGoal from "./components/StepGoal";
import StepLoading from "./components/StepLoading";
import StepResult from "./components/StepResult";
import ProfileTab from "./components/ProfileTab";
import RecipesTab from "./components/RecipesTab";
import WorkoutTab from "./components/WorkoutTab";
import CalorieTab from "./components/CalorieTab";
import AdminRecipesTab from "./components/AdminRecipesTab";
import AuthScreen from "./components/AuthScreen";
import { calculateProfile, isLoggedIn, logout, getLatestProfile, getMe } from "./api";

const TOTAL = 8; // name, gender, age, height, weight, activity, goal, review

export default function App() {
  const [view, setView] = useState("calc"); // "calc" | "profile" | "recipes" | "workout" | "calorie" | "admin"
  const [loggedIn, setLoggedIn] = useState(isLoggedIn());
  const [hasProfile, setHasProfile] = useState(false);
  const [isAdmin, setIsAdmin] = useState(false);
  const [step, setStep] = useState(0);
  const [form, setForm] = useState({
    name: "", gender: "", age: "", height_cm: "", weight_kg: "", activity: "", goal: "",
  });
  const [result, setResult] = useState(null);
  const [error, setError] = useState("");

  const update = (k, v) => setForm((f) => ({ ...f, [k]: v }));
  const next = () => setStep((s) => s + 1);
  const back = () => setStep((s) => Math.max(0, s - 1));

  const submit = async () => {
    setError("");
    setStep(8); // loading
    try {
      const payload = {
        ...form,
        age: Number(form.age),
        height_cm: Number(form.height_cm),
        weight_kg: Number(form.weight_kg),
      };
      const res = await calculateProfile(payload);
      setResult(res);
      setHasProfile(true); // calculator creates the profile
      setStep(9);
    } catch (e) {
      setError(e.message);
      setStep(7);
    }
  };

  const doLogout = () => {
    logout();
    setLoggedIn(false);
    setHasProfile(false);
    setIsAdmin(false);
    setView("calc");
    setStep(0);
  };

  const restart = () => {
    setForm({ name: "", gender: "", age: "", height_cm: "", weight_kg: "", activity: "", goal: "" });
    setResult(null); setStep(0);
  };

  // When logged in, check whether a profile already exists and load admin flag.
  const checkProfile = async () => {
    if (!loggedIn) return;
    try {
      const [p, me] = await Promise.all([getLatestProfile(), getMe()]);
      if (p) setHasProfile(true);
      if (me) setIsAdmin(!!me.is_admin);
    } catch {
      /* ignore */
    }
  };

  useEffect(() => {
    if (loggedIn) checkProfile();
  }, [loggedIn]);

  return (
    <div className="app">
      <div className="card">
        <div className="brand">
          <div className="logo">🥗</div>
          <h2>HealthApp</h2>
        </div>
        {!loggedIn ? (
          <AuthScreen onDone={() => { setLoggedIn(true); checkProfile(); }} />
        ) : (
          <>
            <div className="topbar">
              <button className="btn ghost small" onClick={doLogout}>Log out</button>
            </div>
            <div className="tabs">
              <button className={`tab ${view === "calc" ? "active" : ""}`} onClick={() => setView("calc")}>Calculator</button>
              {hasProfile && (
                <button className={`tab ${view === "profile" ? "active" : ""}`} onClick={() => setView("profile")}>Profile</button>
              )}
              {hasProfile && (
                <button className={`tab ${view === "recipes" ? "active" : ""}`} onClick={() => setView("recipes")}>Recipes</button>
              )}
              {hasProfile && (
                <button className={`tab ${view === "workout" ? "active" : ""}`} onClick={() => setView("workout")}>Workout</button>
              )}
              {hasProfile && (
                <button className={`tab ${view === "calorie" ? "active" : ""}`} onClick={() => setView("calorie")}>Calories</button>
              )}
              {isAdmin && (
                <button className={`tab ${view === "admin" ? "active" : ""}`} onClick={() => setView("admin")}>Admin</button>
              )}
            </div>

            {view === "calc" && (
              <>
                {step < 8 && <ProgressBar current={step} total={TOTAL} />}
                {step === 0 && <StepName value={form.name} onChange={(v) => update("name", v)} onNext={next} />}
                {step === 1 && <StepGender value={form.gender} onChange={(v) => update("gender", v)} onNext={next} onBack={back} />}
                {step === 2 && <StepAge value={form.age} onChange={(v) => update("age", v)} onNext={next} onBack={back} />}
                {step === 3 && <StepHeight value={form.height_cm} onChange={(v) => update("height_cm", v)} onNext={next} onBack={back} />}
                {step === 4 && <StepWeight value={form.weight_kg} onChange={(v) => update("weight_kg", v)} onNext={next} onBack={back} />}
                {step === 5 && <StepActivity value={form.activity} onChange={(v) => update("activity", v)} onNext={next} onBack={back} />}
                {step === 6 && <StepGoal value={form.goal} onChange={(v) => update("goal", v)} onNext={next} onBack={back} />}
                {step === 7 && <StepLoading form={form} onSubmit={submit} onBack={back} error={error} />}
                {step === 8 && <div className="sub">Crunching your numbers…</div>}
                {step === 9 && result && (
                  <StepResult result={result} onRestart={restart} onViewProfile={() => setView("profile")} />
                )}
              </>
            )}

            {view === "profile" && <ProfileTab />}
            {view === "recipes" && <RecipesTab />}
            {view === "workout" && <WorkoutTab />}
            {view === "calorie" && <CalorieTab />}
            {view === "admin" && isAdmin && <AdminRecipesTab />}
          </>
        )}
      </div>
    </div>
  );
}
