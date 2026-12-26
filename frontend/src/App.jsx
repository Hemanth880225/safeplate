import { useState } from "react";
import { getToken, session, setToken } from "./api.js";
import AuthPage from "./AuthPage.jsx";
import ChatPage from "./ChatPage.jsx";
import HomePage from "./HomePage.jsx";
import ProfilePage from "./ProfilePage.jsx";

export default function App() {
  const [token, setTokenState] = useState(getToken());
  const [page, setPage] = useState("chat");
  const [authMode, setAuthMode] = useState(null); // null shows the home page
  const [messages, setMessages] = useState([]); // kept here so switching pages keeps the chat

  function login(newToken) {
    setToken(newToken);
    setTokenState(newToken);
    setMessages([]);
    setPage("chat");
  }

  session.onExpired = () => login(null);

  if (!token) {
    return authMode
      ? <AuthPage startMode={authMode} onLogin={login} onHome={() => setAuthMode(null)} />
      : <HomePage onStart={setAuthMode} />;
  }

  return (
    <>
      <header>
        <span className="brand">🍽️ SafePlate</span>
        <nav>
          <button aria-pressed={page === "chat"} onClick={() => setPage("chat")}>Order</button>
          <button aria-pressed={page === "profile"} onClick={() => setPage("profile")}>Profile</button>
          <button onClick={() => login(null)}>Log out</button>
        </nav>
      </header>
      {page === "chat" ? <ChatPage messages={messages} setMessages={setMessages} /> : <ProfilePage />}
    </>
  );
}
