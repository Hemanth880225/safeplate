// The live cart, and the status of recent orders.

const STATUS = {
  PLACED: "Order placed",
  ACCEPTED: "Restaurant accepted",
  PREPARING: "Being cooked",
  OUT_FOR_DELIVERY: "On the way",
  DELIVERED: "Delivered",
  CANCELLED: "Cancelled",
};

export default function SidePanel({ cart, orders, onRemove, onCancel }) {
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
          </>
        )}
      </section>
      {orders.length > 0 && (
        <section className="card">
          <h2>My orders</h2>
          <ul>
            {orders.slice(0, 3).map((order) => (
              <li key={order.order_id}>
                <span>#{order.order_id} {order.restaurant_name}, ₹{order.total}</span>
                <strong>{STATUS[order.status]}</strong>
                {["PLACED", "ACCEPTED"].includes(order.status) && (
                  <button className="link" onClick={() => onCancel(order.order_id)}>Cancel order</button>
                )}
              </li>
            ))}
          </ul>
        </section>
      )}
    </aside>
  );
}
