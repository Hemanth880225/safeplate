import { useState } from "react";
import { api } from "./api.js";
import Logo from "./Logo.jsx";
import PasswordInput from "./PasswordInput.jsx";
import ProfileFields, { EMPTY_PROFILE, toProfileBody } from "./ProfileFields.jsx";

const TITLES = { login: "Log in", signup: "Create account", reset: "Set new password" };

export default function AuthPage({ startMode, onLogin, onHome }) {
  const [mode, setMode] = useState(startMode);
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [code, setCode] = useState("");
  const [profile, setProfile] = useState(EMPTY_PROFILE);
  const [account, setAccount] = useState(null); // holds the new recovery code
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  function switchTo(next) {
    setMode(next);
    setPassword("");
    setError("");
  }

  async function submit(event) {
    event.preventDefault(); // stop the browser reloading the page
    setError("");
    setBusy(true);
    try {
      const body = { email, password };
      if (mode === "signup") body.profile = toProfileBody(profile);
      if (mode === "reset") body.recovery_code = code;
      const result = await api(`/api/auth/${mode}`, "POST", body);
      if (result.recovery_code) setAccount(result); // show the code before going on
      else onLogin(result.token);
    } catch (problem) {
      setError(problem.message);
    }
    setBusy(false);
  }

  if (account) {
    return (
      <main className="card auth">
        <h1>Save your recovery code</h1>
        <p>If you forget your password, this code is the only way back in. It is shown once.</p>
        <p className="code">{account.recovery_code}</p>
        <button className="primary" onClick={() => onLogin(account.token)}>I have saved it</button>
      </main>
    );
  }

  return (
    <main className="card auth">
      <button className="link" onClick={onHome}>← Home</button>
      <h1><Logo /></h1>
      <p>Order food by chatting. Your allergies and diet are always respected.</p>
      <form onSubmit={submit}>
        <label>
          Email
          <input type="email" required value={email} onChange={(e) => setEmail(e.target.value)} />
        </label>
        {mode === "reset" && (
          <label>
            Recovery code (shown when you created the account)
            <input required value={code} autoComplete="off" onChange={(e) => setCode(e.target.value)} />
          </label>
        )}
        <PasswordInput key={mode} required value={password}
          label={{ login: "Password", signup: "Password (at least 8 characters)", reset: "New password (at least 8 characters)" }[mode]}
          minLength={mode === "login" ? 1 : 8}
          autoComplete={mode === "login" ? "current-password" : "new-password"}
          onChange={(e) => setPassword(e.target.value)} />
        {mode === "signup" && <ProfileFields profile={profile} onChange={setProfile} />}
        {error && <p className="error" role="alert">{error}</p>}
        <button className="primary" disabled={busy}>{TITLES[mode]}</button>
      </form>
      <div className="links">
        {mode === "login" && (
          <>
            <button className="link" onClick={() => switchTo("signup")}>New here? Create an account</button>
            <button className="link" onClick={() => switchTo("reset")}>Forgot password?</button>
          </>
        )}
        {mode !== "login" && (
          <button className="link" onClick={() => switchTo("login")}>Back to log in</button>
        )}
      </div>
    </main>
  );
}
