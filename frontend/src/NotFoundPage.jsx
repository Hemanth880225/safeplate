// Shown for an address that does not exist.
import { Cravings } from "./HomeSections.jsx";
import Logo from "./Logo.jsx";

export default function NotFoundPage({ loggedIn, go }) {
  const next = loggedIn ? "/menu" : "/register";
  return (
    <div className="home lost">
      <header>
        <Logo />
        <button onClick={() => go(loggedIn ? "/chat" : "/login")}>{loggedIn ? "My chat" : "Log in"}</button>
      </header>

      <main>
        <div className="big" role="img" aria-label="404">
          <span>4</span>
          <img src="/slides/jamun.jpg" alt="" />
          <span>4</span>
        </div>
        <h1>This dish is <em>not on the menu</em></h1>
        <p>The page you asked for does not exist. The food still does.</p>
        <button className="primary" onClick={() => go(loggedIn ? "/chat" : "/")}>
          {loggedIn ? "Back to ordering" : "Go to home"}
        </button>
        <Cravings onPick={() => go(next)} />
      </main>

      <footer>
        Allergy checks use the allergens each restaurant lists. For a severe allergy, also tell the restaurant.
      </footer>
    </div>
  );
}
