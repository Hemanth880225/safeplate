// The bar at the top of every page, for visitors and for logged-in users.
import Logo from "./Logo.jsx";

const ICONS = {
  "/menu": "M4 3v7a3 3 0 0 0 6 0V3M7 3v18M17 21V3c-2 1-3.5 4-3.5 8H17",
  "/chat": "M4 5h16v11H9l-5 4z",
  "/cart": "M3 4h2l2.5 11h10L20 7H6M9 20h.01M17 20h.01",
  "/about": "M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18zM12 11v6M12 7.5v.5",
};
const TABS = [["/menu", "Menu"], ["/chat", "Ask Genie"], ["/cart", "Cart"], ["/about", "About"]];

function Icon({ path }) {
  return (
    <svg viewBox="0 0 24 24" width="18" height="18" aria-hidden="true" fill="none"
      stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
      <path d={path} />
    </svg>
  );
}

export default function Header({ loggedIn, path, go, me, cartCount, onLogout }) {
  const home = loggedIn ? "/menu" : "/";
  return (
    <header className="topbar">
      <div>
        <a href={home} aria-label="SafePlate home" onClick={(e) => { e.preventDefault(); go(home); }}>
          <Logo />
        </a>
        <nav aria-label="Main">
          {TABS.filter(([to]) => loggedIn || to === "/about").map(([to, name]) => (
            <button key={to} className="tab" aria-current={path === to ? "page" : undefined} onClick={() => go(to)}>
              <Icon path={ICONS[to]} />{name}
              {to === "/cart" && cartCount > 0 && <span className="count">{cartCount}</span>}
            </button>
          ))}
        </nav>
        {loggedIn ? (
          <div className="account">
            <button className="me" aria-current={path === "/profile" ? "page" : undefined} onClick={() => go("/profile")}>
              <Avatar photo={me.image} />
              <span>{me.name.split(" ")[0] || "Profile"}</span>
            </button>
            <button className="quiet" onClick={onLogout}>Log out</button>
          </div>
        ) : (
          <div className="account">
            <button className="quiet" onClick={() => go("/login")}>Log in</button>
            <button className="primary" onClick={() => go("/register")}>Create account</button>
          </div>
        )}
      </div>
    </header>
  );
}

export function Avatar({ photo, large }) {
  return (
    <span className={large ? "avatar large" : "avatar"}>
      {photo ? <img src={photo} alt="" /> : <Icon path="M12 12a4 4 0 1 0 0-8 4 4 0 0 0 0 8zM4 21c0-4 3.6-6 8-6s8 2 8 6" />}
    </span>
  );
}
