// The live cart, and the status of recent orders.

export const STATUS = {
  PLACED: "Order placed",
  ACCEPTED: "Restaurant accepted",
  PREPARING: "Being cooked",
  OUT_FOR_DELIVERY: "On the way",
  DELIVERED: "Delivered",
  CANCELLED: "Cancelled",
};

const STEPS = ["PLACED", "ACCEPTED", "PREPARING", "OUT_FOR_DELIVERY", "DELIVERED"];

function Progress({ status }) {
  const reached = STEPS.indexOf(status);
  return (
    <div className="progress" role="progressbar" aria-label="Order progress"
      aria-valuemin={1} aria-valuemax={STEPS.length} aria-valuenow={reached + 1}>
      {STEPS.map((step, i) => <span key={step} className={i <= reached ? "done" : ""} />)}
    </div>
  );
}

export function Orders({ orders, onCancel }) {
  if (orders.length === 0) return null;
  return (
    <section className="card">
      <h2>My orders</h2>
      <ul>
        {orders.slice(0, 3).map((order) => (
          <li key={order.order_id}>
            <span>#{order.order_id} {order.restaurant_name}, ₹{order.total}</span>
            <strong>{STATUS[order.status]}</strong>
            {order.status !== "CANCELLED" && <Progress status={order.status} />}
            {["PLACED", "ACCEPTED"].includes(order.status) && (
              <button className="link" onClick={() => onCancel(order.order_id)}>Cancel order</button>
            )}
          </li>
        ))}
      </ul>
    </section>
  );
}

export default function SidePanel({ cart, orders, onRemove, onCancel, onCheckout }) {
  return (
    <aside>
      <section className="card">
        <h2>Cart</h2>
        {!cart?.items.length && <p className="muted">Your cart is empty.</p>}
        {cart?.items.length > 0 && (
          <>
            <p className="muted">{cart.restaurant_name}, about {cart.eta_minutes} minutes</p>
            <ul>
              {cart.items.map((item) => (
                <li key={item.dish_id}>
                  <span>{item.quantity} × {item.name}</span>
                  <span>₹{item.line_total}</span>
                  <button className="link" onClick={() => onRemove(item.dish_id)}>Remove</button>
                </li>
              ))}
            </ul>
            <p className="total">Total ₹{cart.total}</p>
            <button className="primary wide" onClick={onCheckout}>Go to cart</button>
          </>
        )}
      </section>
      <Orders orders={orders} onCancel={onCancel} />
    </aside>
  );
}
