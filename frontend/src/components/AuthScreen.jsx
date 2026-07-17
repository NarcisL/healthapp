import { useState } from "react";
import { register, login } from "../api";

export default function AuthScreen({ onDone }) {
  const [mode, setMode] = useState("login");
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [confirm, setConfirm] = useState("");
  const [error, setError] = useState("");

  const submit = async (e) => {
    e.preventDefault();
    setError("");
    if (mode === "register") {
      if (username.length < 6) { setError("Username must be at least 6 characters"); return; }
      if (password.length < 8) { setError("Password must be at least 8 characters"); return; }
      if (password !== confirm) { setError("Passwords do not match"); return; }
    }
    try {
      if (mode === "login") await login(username, password);
      else await register(username, password, confirm);
      onDone?.();
    } catch (err) {
      setError(err.message);
    }
  };

  return (
    <form onSubmit={submit}>
      <div className="brand">
        <div className="logo">🥗</div>
        <h2>HealthApp</h2>
      </div>
      <h1>{mode === "login" ? "Welcome back" : "Create account"}</h1>
      <input
        className="input"
        placeholder="Username (min 6)"
        value={username}
        onChange={(e) => setUsername(e.target.value)}
      />
      <input
        className="input"
        type="password"
        placeholder="Password (min 8)"
        value={password}
        onChange={(e) => setPassword(e.target.value)}
      />
      {mode === "register" && (
        <input
          className="input"
          type="password"
          placeholder="Confirm password"
          value={confirm}
          onChange={(e) => setConfirm(e.target.value)}
        />
      )}
      {error && <p style={{ color: "red" }}>{error}</p>}
      <button className="btn" type="submit">
        {mode === "login" ? "Log in" : "Sign up"}
      </button>
      <button
        className="btn ghost"
        type="button"
        onClick={() => {
          setError("");
          setMode(mode === "login" ? "register" : "login");
        }}
      >
        {mode === "login" ? "Need an account?" : "Have an account?"}
      </button>
    </form>
  );
}
