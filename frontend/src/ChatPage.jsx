import { useEffect, useRef, useState } from "react";
import { api, chat } from "./api.js";
import DishCards from "./DishCards.jsx";
import SidePanel from "./SidePanel.jsx";

const EXAMPLES = ["Something spicy under ₹300", "A vegetarian dinner without dairy", "Biryani for two"];

export default function ChatPage({ messages, setMessages }) {
  const [text, setText] = useState("");
  const [busy, setBusy] = useState(false);
  const [waiting, setWaiting] = useState(false); // a preview is waiting for yes or no
  const [cart, setCart] = useState(null);
  const [orders, setOrders] = useState([]);
  const [avoid, setAvoid] = useState([]); // the user's allergies, for the badges
  const list = useRef(null);

  const add = (from, content) => setMessages((list) => [...list, { from, content }]);

  function refresh() {
    api("/api/cart").then(setCart).catch(() => {});
    api("/api/orders").then(setOrders).catch(() => {});
    api("/api/profile").then((profile) => setAvoid(profile.allergens)).catch(() => {});
  }

  // Load now, then every 10 seconds so order status moves by itself.
  useEffect(() => {
    refresh();
    const timer = setInterval(refresh, 10000);
    return () => clearInterval(timer);
  }, []);

  useEffect(() => {
    list.current.scrollTop = list.current.scrollHeight;
  }, [messages]);

  async function send(message) {
    if (!message.trim() || busy) return;
    add("me", message);
    setText("");
    setBusy(true);
    setWaiting(false);
    try {
      await chat(message, (event) => {
        if (event.type === "tool") add("step", event.text);
        else if (event.type === "preview") setWaiting(true);
        else if (event.type === "order") setWaiting(false);
        else if (event.type === "dishes") add("dishes", event.dishes);
        else if (event.text) add(event.type === "reply" ? "genie" : event.type, event.text);
        if (["cart", "order", "notice"].includes(event.type)) refresh();
      });
    } catch (problem) {
      add("error", problem.message);
    }
    setBusy(false);
    refresh();
  }

  async function change(path, method, body) {
    try {
      await api(path, method, body);
    } catch (problem) {
      add("error", problem.message);
    }
    setWaiting(false);
    refresh();
  }

  return (
    <div className="layout">
      <main className="card chat">
        <div className="messages" aria-live="polite" ref={list}>
          {messages.length === 0 && (
            <div className="muted">
              <p>Tell me what you feel like eating. For example:</p>
              <div className="chips">
                {EXAMPLES.map((example) => <button key={example} onClick={() => send(example)}>{example}</button>)}
              </div>
            </div>
          )}
          {messages.map((m, i) => m.from === "dishes"
            ? <DishCards key={i} dishes={m.content} avoid={avoid}
                onAdd={(dish) => change("/api/cart/items", "POST", { dish_id: dish.dish_id })} />
            : <p key={i} className={`message ${m.from}`}>{m.content}</p>)}
          {busy && <p className="typing" role="status" aria-label="Genie is working"><i /><i /><i /></p>}
        </div>
        {waiting && !busy && (
          <div className="confirm">
            <button className="primary" onClick={() => send("yes")}>Yes, place the order</button>
            <button onClick={() => send("no")}>No, not now</button>
          </div>
        )}
        <form className="composer" onSubmit={(e) => { e.preventDefault(); send(text); }}>
          <input value={text} maxLength={1000} placeholder="Type your order"
            aria-label="Message to Genie" onChange={(e) => setText(e.target.value)} />
          <button className="primary" disabled={busy}>Send</button>
        </form>
      </main>
      <SidePanel cart={cart} orders={orders} onReview={() => send("show me the order preview")}
        onRemove={(id) => change(`/api/cart/items/${id}`, "PUT", { quantity: 0 })}
        onCancel={(id) => change(`/api/orders/${id}/cancel`, "POST")} />
    </div>
  );
}
