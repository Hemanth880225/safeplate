import { useState } from "react";
import { api } from "./api.js";
import ProfileFields, { EMPTY_PROFILE, toProfileBody } from "./ProfileFields.jsx";

export default function AuthPage({ onLogin }) {
  const [signingUp, setSigningUp] = useState(false);
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [profile, setProfile] = useState(EMPTY_PROFILE);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function submit(event) {
    event.preventDefault(); // stop the browser reloading the page
    setError("");
    setBusy(true);
    try {
      const body = { email, password };
      if (signingUp) body.profile = toProfileBody(profile);
      const { token } = await api(signingUp ? "/api/auth/signup" : "/api/auth/login", "POST", body);
      onLogin(token);
    } catch (problem) {
      setError(problem.message);
      setBusy(false);
    }
  }

  return (
    <main className="card auth">
      <h1>SafePlate</h1>
      <p>Order food by chatting. Your allergies and diet are always respected.</p>
      <form onSubmit={submit}>
        <label>
          Email
          <input type="email" required value={email} onChange={(e) => setEmail(e.target.value)} />
        </label>
        <label>
          Password {signingUp && "(at least 8 characters)"}
          <input type="password" required minLength={signingUp ? 8 : 1} value={password}
            onChange={(e) => setPassword(e.target.value)} />
        </label>
        {signingUp && <ProfileFields profile={profile} onChange={setProfile} />}
        {error && <p className="error" role="alert">{error}</p>}
        <button className="primary" disabled={busy}>{signingUp ? "Create account" : "Log in"}</button>
      </form>
      <button className="link" onClick={() => { setSigningUp(!signingUp); setError(""); }}>
        {signingUp ? "I already have an account" : "New here? Create an account"}
      </button>
    </main>
  );
}
