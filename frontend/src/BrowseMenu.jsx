// Restaurants in your city. The server already removes what your diet and allergies rule out.
import { useEffect, useState } from "react";
import { api } from "./api.js";
import DishCards from "./DishCards.jsx";

const DIETS = [["veg", "Vegetarian"], ["jain", "Jain"], ["eggetarian", "Veg + egg"], ["nonveg", "Non-veg"]];
const CITIES = ["Bengaluru", "Mumbai", "Delhi", "Hyderabad", "Chennai", "Pune"];

export default function BrowseMenu({ onAdd, onProfileChange }) {
  const [profile, setProfile] = useState(null);
  const [restaurants, setRestaurants] = useState(null);
  const [menu, setMenu] = useState(null); // the full menu of one restaurant
  const [query, setQuery] = useState("");
  const [maxPrice, setMaxPrice] = useState("");
  const [error, setError] = useState("");

  const fail = (problem) => setError(problem.message);

  useEffect(() => {
    api("/api/profile").then(setProfile).catch(fail);
  }, []);

  // Search again when the profile or a filter changes, after a short pause in typing.
  useEffect(() => {
    if (!profile) return;
    const timer = setTimeout(() => {
      const filters = new URLSearchParams({ limit: 12 });
      if (query) filters.set("query", query);
      if (maxPrice) filters.set("max_price", maxPrice);
      api(`/api/restaurants?${filters}`).then(setRestaurants).catch(fail);
    }, 300);
    return () => clearTimeout(timer);
  }, [profile, query, maxPrice]);

  async function change(changes) {
    setError("");
    // A new city means a new starting point, so the old coordinates are dropped.
    const body = { ...profile, ...changes, ...(changes.city ? { lat: null, lng: null } : {}) };
    try {
      setProfile(await api("/api/profile", "PUT", body));
      setMenu(null);
      onProfileChange();
    } catch (problem) {
      fail(problem);
    }
  }

  if (!profile) return <p className="muted">{error || "Loading…"}</p>;

  return (
    <div className="browse">
      <div className="browse-head">
        <h1>Food for you in {profile.city}</h1>
        <label>
          City
          <select value={profile.city} onChange={(e) => change({ city: e.target.value })}>
            {CITIES.map((city) => <option key={city}>{city}</option>)}
          </select>
        </label>
      </div>
      <div className="chips" role="group" aria-label="Diet">
        {DIETS.map(([value, label]) => (
          <button key={value} aria-pressed={profile.diet === value} onClick={() => change({ diet: value })}>{label}</button>
        ))}
      </div>
      <p className="muted">
        {profile.allergens.length
          ? `Hiding dishes with ${profile.allergens.join(", ").replaceAll("_", " ")}. `
          : "No allergies saved. "}
        Diet and city are saved to your profile. Photos show the kind of dish, not the exact plate.
      </p>
      {error && <p className="error" role="alert">{error}</p>}

      {menu ? (
        <>
          <button className="link" onClick={() => setMenu(null)}>← All restaurants</button>
          <h2>{menu.name}</h2>
          {!menu.is_open && <p className="error">Closed right now, so it cannot take orders.</p>}
          <DishCards avoid={profile.allergens} onAdd={onAdd}
            dishes={menu.dishes.map((dish) => ({ ...dish, restaurant_name: menu.name }))} />
        </>
      ) : (
        <>
          <div className="filters">
            <input type="search" value={query} placeholder="Search a dish, e.g. biryani" aria-label="Dish name"
              onChange={(e) => setQuery(e.target.value)} />
            <input type="number" min="1" value={maxPrice} placeholder="Max ₹ per dish" aria-label="Highest price"
              onChange={(e) => setMaxPrice(e.target.value)} />
          </div>
          {restaurants?.length === 0 && <p>Nothing open right now matches these choices.</p>}
          {restaurants?.map((r) => (
            <section key={r.restaurant_id}>
              <div className="place">
                <h2>{r.name}</h2>
                <small>{r.cuisine} · ★ {r.rating} · from {r.eta_minutes} min</small>
                <button className="link"
                  onClick={() => api(`/api/restaurants/${r.restaurant_id}/menu`).then(setMenu).catch(fail)}>
                  Full menu
                </button>
              </div>
              <DishCards avoid={profile.allergens} onAdd={onAdd}
                dishes={r.matching_dishes.map((dish) => ({ ...dish, restaurant_name: r.name }))} />
            </section>
          ))}
        </>
      )}
    </div>
  );
}
