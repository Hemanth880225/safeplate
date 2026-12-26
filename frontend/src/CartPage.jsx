// The full cart: change quantities, review the order, then say yes to place it.
// The server only places an order that carries the confirmation id from a preview.
import { useEffect, useState } from "react";
import { api } from "./api.js";
import { Orders } from "./SidePanel.jsx";

export default function CartPage({ cart, orders, onQuantity, onCancel, onPlaced, go }) {
  const [preview, setPreview] = useState(null);
  const [agreed, setAgreed] = useState(false); // needed again for large totals
  const [placed, setPlaced] = useState(null);
  const [problem, setProblem] = useState("");
  const [busy, setBusy] = useState(false);

  // A preview is only good for the cart it showed, so a change throws it away.
  const contents = cart?.items.map((item) => `${item.dish_id}:${item.quantity}`).join();
  useEffect(() => {
    setPreview(null);
    setAgreed(false);
    setProblem("");
  }, [contents]);

  async function run(action) {
    setBusy(true);
    setProblem("");
    try {
      await action();
    } catch (failed) {
      setProblem(failed.message);
      setPreview(null);
    }
    setBusy(false);
  }

  const review = () => run(async () => {
    setPlaced(null);
    setPreview(await api("/api/orders/preview", "POST"));
  });

  const place = () => run(async () => {
    setPlaced(await api("/api/orders", "POST",
      { confirmation_id: preview.confirmation_id, confirm_high_value: agreed }));
    setPreview(null);
    onPlaced();
  });

  if (!cart) return <main className="page cart-page"><p className="muted">Loading...</p></main>;

  return (
    <main className="page cart-page">
      <h1>Your cart</h1>
      {placed && (
        <p className="placed" role="status">
          Order #{placed.order_id} placed with {placed.restaurant_name}. You can follow it below.
        </p>
      )}
      {cart.items.length === 0 ? (
        <section className="card empty">
          <p className="muted">Your cart is empty.</p>
          <button className="primary" onClick={() => go("/menu")}>Browse the menu</button>
        </section>
      ) : (
        <div className="checkout">
          <section className="card">
            <h2>{cart.restaurant_name}</h2>
            <p className="muted">About {cart.eta_minutes} minutes</p>
            <ul className="lines">
              {cart.items.map((item) => (
                <li key={item.dish_id}>
                  <span>{item.name}</span>
                  <span className="stepper">
                    <button aria-label={`One less ${item.name}`}
                      onClick={() => onQuantity(item.dish_id, item.quantity - 1)}>−</button>
                    <b>{item.quantity}</b>
                    <button aria-label={`One more ${item.name}`}
                      onClick={() => onQuantity(item.dish_id, item.quantity + 1)}>+</button>
                  </span>
                  <strong>₹{item.line_total}</strong>
                </li>
              ))}
            </ul>
          </section>
          <section className="card">
            <h2>Order summary</h2>
            <p className="total">Total ₹{cart.total}</p>
            {preview ? (
              <>
                <p><small>Deliver to</small><br />{preview.address || "No address saved"}</p>
                {preview.warnings.map((warning) => <p key={warning} className="warning">{warning}</p>)}
                {preview.needs_high_value_confirmation && (
                  <label className="agree">
                    <input type="checkbox" checked={agreed} onChange={(e) => setAgreed(e.target.checked)} />
                    This is a large order of ₹{preview.cart.total}. I want to place it.
                  </label>
                )}
                <button className="primary wide" onClick={place}
                  disabled={busy || (preview.needs_high_value_confirmation && !agreed)}>
                  Yes, place the order
                </button>
              </>
            ) : (
              <button className="primary wide" onClick={review} disabled={busy}>Review order</button>
            )}
            {problem && <p className="error" role="alert">{problem}</p>}
            <p><small>This is a demo, so no payment is taken.</small></p>
          </section>
        </div>
      )}
      <Orders orders={orders} onCancel={onCancel} />
    </main>
  );
}
