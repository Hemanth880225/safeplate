import { useEffect, useState } from "react";
import { api } from "./api.js";
import Logo from "./Logo.jsx";
import PasswordInput from "./PasswordInput.jsx";
import ProfileFields, { EMPTY_PROFILE, toProfileBody } from "./ProfileFields.jsx";

const TITLES = { login: "Log in", signup: "Create account", reset: "Set new password" };

// The two-sided frame: the form on the left, a picture of what the app does on the right.
function Frame({ onHome, children }) {
  return (
    <div className="split">
      <main className="form-side">
        <div className="top">
          <Logo />
          {onHome && <button className="link" onClick={onHome}>← Home</button>}
        </div>
        <div className="form-box">{children}</div>
      </main>
      <aside className="art-side" aria-hidden="true">
        <img src="/slides/dosa.jpg" alt="" />
        <p className="float ask">“Something spicy under ₹300”<small>You ask in your own words</small></p>
        <p className="float safe-note">✓ No peanut listed<small>Checked for your allergies</small></p>
        <p className="float status">On the way<small>Follow your order live</small></p>
      </aside>
    </div>
  );
}

export default function AuthPage({ mode, onMode, onLogin, onHome }) {
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [code, setCode] = useState("");
  const [profile, setProfile] = useState(EMPTY_PROFILE);
  const [account, setAccount] = useState(null); // holds the new recovery code
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  // A typed password or an old error should not follow you to another form.
  useEffect(() => {
    setPassword("");
    setError("");
  }, [mode]);

  async function submit(event) {
    event.preventDefault(); // stop the browser reloading the page
    setError("");
    setBusy(true);
    try {
      const body = { email, password };
      if (mode === "signup") Object.assign(body, { name, profile: toProfileBody(profile) });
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
      <Frame>
        <h1>Save your recovery code</h1>
        <p>If you forget your password, this code is the only way back in. It is shown once.</p>
        <p className="code">{account.recovery_code}</p>
        <button className="primary" onClick={() => onLogin(account.token)}>I have saved it</button>
      </Frame>
    );
  }

  return (
    <Frame onHome={onHome}>
      <h1>{TITLES[mode]}</h1>
      <p className="muted">
        {mode === "login" && <>New here? <button className="link" onClick={() => onMode("signup")}>Create an account</button></>}
        {mode === "signup" && <>Already have an account? <button className="link" onClick={() => onMode("login")}>Log in</button></>}
        {mode === "reset" && <>Remembered it? <button className="link" onClick={() => onMode("login")}>Back to log in</button></>}
      </p>
      <form onSubmit={submit}>
        {mode === "signup" && (
          <label>
            Name (optional)
            <input value={name} maxLength={60} autoComplete="name" onChange={(e) => setName(e.target.value)} />
          </label>
        )}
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
      {mode === "login" && (
        <div className="links">
          <button className="link" onClick={() => onMode("reset")}>Forgot password?</button>
        </div>
      )}
    </Frame>
  );
}
