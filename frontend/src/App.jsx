import { useState } from "react";
import { getToken, session, setToken } from "./api.js";
import AuthPage from "./AuthPage.jsx";
import ChatPage from "./ChatPage.jsx";
import ProfilePage from "./ProfilePage.jsx";

export default function App() {
  const [token, setTokenState] = useState(getToken());
  const [page, setPage] = useState("chat");
  const [messages, setMessages] = useState([]); // kept here so switching pages keeps the chat

  function login(newToken) {
    setToken(newToken);
    setTokenState(newToken);
    setMessages([]);
    setPage("chat");
  }

  session.onExpired = () => login(null);

  if (!token) return <AuthPage onLogin={login} />;

  return (
    <>
      <header>
        <strong>SafePlate</strong>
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
