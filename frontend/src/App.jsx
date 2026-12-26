import { useEffect, useState } from "react";
import { getToken, session, setToken } from "./api.js";
import AuthPage from "./AuthPage.jsx";
import ChatPage from "./ChatPage.jsx";
import HomePage from "./HomePage.jsx";
import Logo from "./Logo.jsx";
import NotFoundPage from "./NotFoundPage.jsx";
import ProfilePage from "./ProfilePage.jsx";

// Each screen has its own address. The server sends the app for all of them (see main.py).
const AUTH_PATHS = { login: "/login", signup: "/register", reset: "/reset" };

export default function App() {
  const [token, setTokenState] = useState(getToken());
  const [path, setPath] = useState(window.location.pathname);
  const [messages, setMessages] = useState([]); // kept here so switching pages keeps the chat

  function go(to, replace = false) {
    window.history[replace ? "replaceState" : "pushState"](null, "", to);
    setPath(to);
  }

  // The browser's Back and Forward buttons.
  useEffect(() => {
    const sync = () => setPath(window.location.pathname);
    window.addEventListener("popstate", sync);
    return () => window.removeEventListener("popstate", sync);
  }, []);

  const mode = Object.keys(AUTH_PATHS).find((key) => AUTH_PATHS[key] === path);
  // An address that does not fit whether you are logged in is replaced by one that does.
  const known = ["/", "/menu", "/chat", "/profile", ...Object.values(AUTH_PATHS)].includes(path);
  const allowed = !known || (token ? ["/menu", "/chat", "/profile"].includes(path) : path === "/" || Boolean(mode));
  useEffect(() => {
    if (!allowed) go(token ? "/menu" : "/login", true);
  }, [allowed, token]);

  function login(newToken) {
    setToken(newToken);
    setTokenState(newToken);
    setMessages([]);
    go(newToken ? "/menu" : "/");
  }

  session.onExpired = () => login(null);

  if (!known) return <NotFoundPage loggedIn={Boolean(token)} go={go} />;
  if (!allowed) return null; // for the instant before the redirect

  if (!token) {
    const open = (next) => go(AUTH_PATHS[next]);
    return mode
      ? <AuthPage mode={mode} onMode={open} onLogin={login} onHome={() => go("/")} />
      : <HomePage onStart={open} />;
  }

  return (
    <>
      <header>
        <Logo />
        <nav>
          <button aria-pressed={path === "/menu"} onClick={() => go("/menu")}>Menu</button>
          <button aria-pressed={path === "/chat"} onClick={() => go("/chat")}>Ask Genie</button>
          <button aria-pressed={path === "/profile"} onClick={() => go("/profile")}>Profile</button>
          <button onClick={() => login(null)}>Log out</button>
        </nav>
      </header>
      {path === "/profile"
        ? <ProfilePage />
        : <ChatPage view={path} go={go} messages={messages} setMessages={setMessages} />}
    </>
  );
}
