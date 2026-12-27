import { useEffect, useRef, useState } from "react";
import { api, chat, watchOrder } from "./api.js";
import BrowseMenu from "./BrowseMenu.jsx";
import CartPage from "./CartPage.jsx";
import DishCards from "./DishCards.jsx";
import SidePanel, { STATUS } from "./SidePanel.jsx";
import useVoice from "./useVoice.js";

// Photo, what the button says.
const EXAMPLES = [
  ["dosa", "Something spicy under ₹300"],
  ["idli", "A light South Indian meal"],
  ["biryani", "Biryani for two"],
  ["jamun", "Something sweet after dinner"],
];

// The menu, chat and cart pages share the cart and orders, so all three live here.
export default function ChatPage({ view, go, messages, setMessages, onCart }) {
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
  const voice = useVoice(setText, (message) => add("error", message));

  function refresh() {
    api("/api/cart").then(setCart).catch(() => {});
    api("/api/orders").then(setOrders).catch(() => {});
    api("/api/orders/usual").then(setUsual).catch(() => {});
    api("/api/profile").then((profile) => setAvoid(profile.allergens)).catch(() => {});
  }

  useEffect(() => {
    if (cart) onCart(cart); // for the count in the top bar
  }, [cart]);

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
    // The welcome screen starts at the top; a conversation follows its newest message.
    if (list.current) list.current.scrollTop = messages.length ? list.current.scrollHeight : 0;
  }, [messages, view]);

  async function send(message) {
    if (!message.trim() || busy) return;
    voice.stop();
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

  const setQuantity = (id, quantity) => change(`/api/cart/items/${id}`, "PUT", { quantity });
  const cancel = (id) => change(`/api/orders/${id}/cancel`, "POST");

  useEffect(() => {
    if (view !== "/chat") voice.stop();
  }, [view]);

  if (view === "/cart") {
    return (
      <>
        {problem && <p className="error page" role="alert">{problem}</p>}
        <CartPage cart={cart} orders={orders} go={go} onPlaced={refresh} onCancel={cancel} onQuantity={setQuantity} />
      </>
    );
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
        <div className="genie-head">
          <span aria-hidden="true">✦</span>
          <div>
            <h1>Genie</h1>
            <small>Checks your allergies and asks before it orders</small>
          </div>
        </div>
        <div className="messages" aria-live="polite" ref={list}>
          {messages.length === 0 && (
            <div className="welcome">
              <h2>What would you like to eat?</h2>
              <p className="muted">Say it in your own words, or start with one of these.</p>
              {usual?.is_open && (
                <button className="usual" onClick={() => send("Order my usual")}>
                  Your usual: {usual.items.map((i) => i.name).join(", ")} from {usual.restaurant_name}
                </button>
              )}
              <div className="ideas">
                {EXAMPLES.map(([photo, example]) => (
                  <button key={example} onClick={() => send(example)}>
                    <img src={`/slides/${photo}.jpg`} alt="" />{example}
                  </button>
                ))}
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
          <input value={text} maxLength={1000} placeholder={voice.listening ? "Listening…" : "What do you feel like eating?"}
            aria-label="Message to Genie" onChange={(e) => { voice.stop(); setText(e.target.value); }} />
          {voice.supported && (
            <button type="button" className="mic" aria-pressed={voice.listening} onClick={() => voice.toggle(text)}
              aria-label={voice.listening ? "Stop listening" : "Speak your message"}
              title="Speak, check the text, then press Send">
              <svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" strokeWidth="2"
                strokeLinecap="round" aria-hidden="true">
                <rect x="9" y="3" width="6" height="12" rx="3" />
                <path d="M5 11a7 7 0 0 0 14 0M12 18v3" />
              </svg>
            </button>
          )}
          <button className="primary" disabled={busy}>Send</button>
        </form>
      </main>
      )}
      <SidePanel cart={cart} orders={orders} onCheckout={() => go("/cart")}
        onRemove={(id) => setQuantity(id, 0)} onCancel={cancel} />
    </div>
  );
}
