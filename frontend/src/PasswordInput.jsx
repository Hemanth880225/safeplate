import { useState } from "react";

// A password box with a small eye button to show what was typed.
export default function PasswordInput({ label, ...inputProps }) {
  const [shown, setShown] = useState(false);
  return (
    <label>
      {label}
      <span className="password">
        <input {...inputProps} type={shown ? "text" : "password"} />
        <button type="button" aria-label={shown ? "Hide password" : "Show password"}
          aria-pressed={shown} onClick={() => setShown(!shown)}>
          <svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor"
            strokeWidth="2" aria-hidden="true">
            <path d="M2 12s3.5-7 10-7 10 7 10 7-3.5 7-10 7S2 12 2 12z" />
            <circle cx="12" cy="12" r="3" />
            {shown && <path d="M3 3l18 18" />}
          </svg>
        </button>
      </span>
    </label>
  );
}
