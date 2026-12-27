import { useEffect, useState } from "react";
import { api, getToken, session, setToken } from "./api.js";
import AboutPage from "./AboutPage.jsx";
import AuthPage from "./AuthPage.jsx";
import ChatPage from "./ChatPage.jsx";
import HomePage from "./HomePage.jsx";
import Header from "./Header.jsx";
import NotFoundPage from "./NotFoundPage.jsx";
import ProfilePage from "./ProfilePage.jsx";

// Each screen has its own address. The server sends the app for all of them (see main.py).
const AUTH_PATHS = { login: "/login", signup: "/register", reset: "/reset" };

export default function App() {
  const [token, setTokenState] = useState(getToken());
  const [path, setPath] = useState(window.location.pathname);
  const [messages, setMessages] = useState([]); // kept here so switching pages keeps the chat

  const [me, setMe] = useState({ name: "", image: null }); // shown in the top bar and on the profile page

  useEffect(() => {
    setMe({ name: "", image: null });
    if (token) api("/api/me").then(setMe).catch(() => {});
  }, [token]);

  const [cartCount, setCartCount] = useState(0);
  const countCart = (cart) => setCartCount(cart.items.reduce((sum, item) => sum + item.quantity, 0));

  useEffect(() => {
    setCartCount(0);
    if (token) api("/api/cart").then(countCart).catch(() => {});
  }, [token]);

  function go(to, replace = false) {
    window.history[replace ? "replaceState" : "pushState"](null, "", to);
    window.dispatchEvent(new PopStateEvent("popstate")); // so "Menu" in the top bar leaves an open restaurant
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
  const known = ["/", "/about", "/menu", "/chat", "/cart", "/profile", ...Object.values(AUTH_PATHS)].includes(path);
  const allowed = !known || path === "/about" || (token ? ["/menu", "/chat", "/cart", "/profile"].includes(path) : path === "/" || Boolean(mode));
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

  const header = (
    <Header loggedIn={Boolean(token)} path={path} go={go} me={me} cartCount={cartCount} onLogout={() => login(null)} />
  );

  if (!known) return <>{header}<NotFoundPage loggedIn={Boolean(token)} go={go} /></>;
  if (!allowed) return null; // for the instant before the redirect

  if (path === "/about") return <>{header}<AboutPage loggedIn={Boolean(token)} go={go} /></>;

  if (!token) {
    const open = (next) => go(AUTH_PATHS[next]);
    return mode
      ? <AuthPage mode={mode} onMode={open} onLogin={login} onHome={() => go("/")} />
      : <>{header}<HomePage onStart={open} /></>;
  }

  return (
    <>
      {header}
      {path === "/profile"
        ? <ProfilePage me={me} onMe={setMe} />
        : <ChatPage view={path} go={go} messages={messages} setMessages={setMessages} onCart={countCart} />}
    </>
  );
}
