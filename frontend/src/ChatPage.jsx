import { useEffect, useRef, useState } from "react";
import { api, chat, watchOrder } from "./api.js";
import BrowseMenu from "./BrowseMenu.jsx";
import DishCards from "./DishCards.jsx";
import SidePanel, { STATUS } from "./SidePanel.jsx";

const EXAMPLES = ["Something spicy under ₹300", "A vegetarian dinner without dairy", "Biryani for two"];

// The menu and the chat share the cart panel, so both live here.
export default function ChatPage({ view, go, messages, setMessages }) {
  const [text, setText] = useState("");
  const [busy, setBusy] = useState(false);
  const [waiting, setWaiting] = useState(false); // a preview is waiting for yes or no
  const [cart, setCart] = useState(null);
  const [orders, setOrders] = useState([]);
  const [avoid, setAvoid] = useState([]); // the user's allergies, for the badges
  const [usual, setUsual] = useState(null); // what they order most often
  const list = useRef(null);
  const watching = useRef(new Map()); // order id -> how to stop watching it

  const add = (from, content) => setMessages((list) => [...list, { from, content }]);

  function refresh() {
    api("/api/cart").then(setCart).catch(() => {});
    api("/api/orders").then(setOrders).catch(() => {});
    api("/api/orders/usual").then(setUsual).catch(() => {});
    api("/api/profile").then((profile) => setAvoid(profile.allergens)).catch(() => {});
  }

  // Load now, then every 10 seconds so order status moves by itself.
  useEffect(() => {
    refresh();
    const timer = setInterval(refresh, 10000);
    return () => clearInterval(timer);
  }, []);

  // Follow every order still on its way, and say in the chat when it moves.
  useEffect(() => {
    for (const { order_id, status } of orders) {
      if (["DELIVERED", "CANCELLED"].includes(status) || watching.current.has(order_id)) continue;
      const stop = new AbortController();
      watching.current.set(order_id, stop);
      let known = status;
      watchOrder(order_id, (event) => {
        if (event.status === known) return;
        known = event.status;
        add("notice", `Order #${order_id} from ${event.restaurant_name}: ${STATUS[event.status]}`);
        refresh();
      }, stop.signal).catch(() => watching.current.delete(order_id)); // tried again on the next refresh
    }
  }, [orders]);

  useEffect(() => () => {
    watching.current.forEach((stop) => stop.abort());
    watching.current.clear();
  }, []);

  useEffect(() => {
    if (list.current) list.current.scrollTop = list.current.scrollHeight;
  }, [messages, view]);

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

  const [problem, setProblem] = useState(""); // shown on the menu, which has no chat

  async function change(path, method, body) {
    setProblem("");
    try {
      await api(path, method, body);
    } catch (problem) {
      add("error", problem.message);
      setProblem(problem.message);
    }
    setWaiting(false);
    refresh();
  }

  return (
    <div className="layout">
      {view === "/menu" ? (
        <main className="card">
          {problem && <p className="error" role="alert">{problem}</p>}
          <BrowseMenu onProfileChange={refresh}
            onAdd={(dish) => change("/api/cart/items", "POST", { dish_id: dish.dish_id })} />
        </main>
      ) : (
      <main className="card chat">
        <div className="messages" aria-live="polite" ref={list}>
          {messages.length === 0 && (
            <div className="muted">
              <p>Tell me what you feel like eating. For example:</p>
              <div className="chips">
                {usual?.is_open && (
                  <button onClick={() => send("Order my usual")}>
                    Your usual: {usual.items.map((i) => i.name).join(", ")} from {usual.restaurant_name}
                  </button>
                )}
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
      )}
      <SidePanel cart={cart} orders={orders} onReview={() => { go("/chat"); send("show me the order preview"); }}
        onRemove={(id) => change(`/api/cart/items/${id}`, "PUT", { quantity: 0 })}
        onCancel={(id) => change(`/api/orders/${id}/cancel`, "POST")} />
    </div>
  );
}
