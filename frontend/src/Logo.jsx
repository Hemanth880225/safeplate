// SafePlate's mark: a plate with a tick in it.
export default function Logo() {
  return (
    <span className="brand">
      <svg viewBox="0 0 32 32" width="28" height="28" aria-hidden="true">
        <circle cx="16" cy="16" r="15" fill="currentColor" />
        <circle cx="16" cy="16" r="10" fill="none" stroke="#fff" strokeOpacity="0.45" strokeWidth="1.5" />
        <path d="M10.5 16.5l4 4 7.5-8" fill="none" stroke="#fff" strokeWidth="3" strokeLinecap="round" strokeLinejoin="round" />
      </svg>
      SafePlate
    </span>
  );
}
