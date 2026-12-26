// Every call to the backend goes through here.

export function getToken() {
  return localStorage.getItem("token");
}

export function setToken(token) {
  if (token) localStorage.setItem("token", token);
  else localStorage.removeItem("token");
}

// Set by App, so an expired token sends the user back to the login page.
export const session = { onExpired: () => {} };

async function request(path, options = {}) {
  const headers = { "Content-Type": "application/json" };
  if (getToken()) headers.Authorization = `Bearer ${getToken()}`;
  const response = await fetch(path, { ...options, headers });
  if (response.status === 401 && getToken()) session.onExpired();
  if (!response.ok) {
    const body = await response.json().catch(() => ({}));
    // FastAPI sends a string, or a list of field errors.
    const detail = Array.isArray(body.detail)
      ? body.detail.map((e) => `${e.loc.at(-1)}: ${e.msg.replace("Value error, ", "")}`).join(". ")
      : body.detail;
    throw new Error(detail || "Something went wrong. Please try again.");
  }
  return response;
}

export async function api(path, method = "GET", body) {
  const response = await request(path, { method, body: body && JSON.stringify(body) });
  return response.json();
}

// The chat reply arrives as a stream of events; call onEvent for each one.
export async function chat(message, onEvent) {
  const response = await request("/api/chat", { method: "POST", body: JSON.stringify({ message }) });
  await readEvents(response, onEvent);
}

// Status changes of one order, pushed by the server as they happen.
export async function watchOrder(orderId, onEvent, signal) {
  await readEvents(await request(`/api/orders/${orderId}/events`, { signal }), onEvent);
}

async function readEvents(response, onEvent) {
  const reader = response.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";
  while (true) {
    const { value, done } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true });
    const parts = buffer.split("\n\n"); // an event ends with a blank line
    buffer = parts.pop(); // keep the unfinished part for next time
    for (const part of parts) {
      if (part.startsWith("data: ")) onEvent(JSON.parse(part.slice(6)));
    }
  }
}
