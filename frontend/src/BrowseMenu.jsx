// Restaurants in your city; open one to see its menu. Searching a dish or a price shows dishes directly.
// The server already removes what your diet and allergies rule out.
import { useEffect, useLayoutEffect, useRef, useState } from "react";
import { api } from "./api.js";
import DishCards from "./DishCards.jsx";
import { dishPhoto } from "./dishPhoto.js";

const DIETS = [["veg", "Vegetarian"], ["jain", "Jain"], ["eggetarian", "Veg + egg"], ["nonveg", "Non-veg"]];
const CITIES = ["Bengaluru", "Mumbai", "Delhi", "Hyderabad", "Chennai", "Pune"];

// The data has no restaurant photos, so one of its dishes stands in. No two restaurants get the same one:
// when a photo is taken, the earlier restaurant moves to another of its dishes if it can.
// Any still without one gets a dining room picture. 13 is the most that can be left over in one city.
const PLACES = [18823960, 1872892, 35833817, 8202730, 7931037, 11794317, 10135114, 3848879, 31138742,
  20436149, 8495947, 31071253, 18832554].map((id) => `/places/place-${id}.jpg`);

function pickPhotos(restaurants, dishNames) {
  const owner = new Map(); // photo -> restaurant id
  const place = (id, tried) => (dishNames[id] ?? []).some((name) => {
    const photo = dishPhoto(name);
    if (!photo || tried.has(photo)) return false;
    tried.add(photo);
    if (owner.has(photo) && !place(owner.get(photo), tried)) return false;
    owner.set(photo, id);
    return true;
  });
  restaurants.forEach((r) => place(r.restaurant_id, new Set()));
  const photos = Object.fromEntries([...owner].map(([photo, id]) => [id, photo]));
  restaurants.filter((r) => !photos[r.restaurant_id])
    .forEach((r, i) => { photos[r.restaurant_id] = PLACES[i % PLACES.length]; });
  return photos;
}

export default function BrowseMenu({ onAdd, onProfileChange }) {
  const [profile, setProfile] = useState(null);
  const [restaurants, setRestaurants] = useState(null);
  const [menu, setMenu] = useState(null); // the full menu of one restaurant
  const [dishNames, setDishNames] = useState({});
  const [query, setQuery] = useState("");
  const [maxPrice, setMaxPrice] = useState("");
  const [error, setError] = useState("");

  const fail = (problem) => setError(problem.message);
  const listScroll = useRef(0); // where the restaurant list was, to return there

  // An open restaurant has its own step in the browser's history, so Back closes it.
  function showFromHistory() {
    const id = window.history.state?.restaurant;
    if (!id) return setMenu(null);
    api(`/api/restaurants/${id}/menu`).then((found) => {
      if (window.history.state?.restaurant !== id) return; // Back was pressed while loading
      setMenu(found);
      window.scrollTo(0, 0);
    }).catch((problem) => {
      window.history.replaceState(null, "");
      fail(problem);
    });
  }

  useEffect(() => {
    showFromHistory(); // also after a refresh, or coming back from another page
    window.addEventListener("popstate", showFromHistory);
    return () => window.removeEventListener("popstate", showFromHistory);
  }, []);

  useLayoutEffect(() => {
    if (!menu) window.scrollTo(0, listScroll.current);
  }, [menu]);

  useEffect(() => {
    api("/api/profile").then(setProfile).catch(fail);
  }, []);

  // Search again when the profile or a filter changes, after a short pause in typing.
  useEffect(() => {
    if (!profile) return;
    api("/api/restaurant-dishes").then(setDishNames).catch(fail);
  }, [profile]);

  useEffect(() => {
    if (!profile) return;
    const timer = setTimeout(() => {
      const filters = new URLSearchParams({ limit: 50 });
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
      window.history.replaceState(null, "");
      setMenu(null);
      onProfileChange();
    } catch (problem) {
      fail(problem);
    }
  }

  const searching = Boolean(query || maxPrice);
  const photos = pickPhotos(restaurants ?? [], dishNames);
  const open = (id) => {
    listScroll.current = window.scrollY;
    window.history.pushState({ restaurant: id }, "");
    showFromHistory();
  };
  // The cover's dish goes last, so the same photo is not shown twice side by side.
  const cover = menu && photos[menu.restaurant_id];
  const menuDishes = menu
    ? [...menu.dishes].sort((a, b) => (dishPhoto(a.name) === cover) - (dishPhoto(b.name) === cover))
    : [];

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
          <button className="link" onClick={() => window.history.back()}>← All restaurants</button>
          <div className="cover">
            {cover && <img src={cover} alt="" />}
            <div>
              <h2>{menu.name}</h2>
              <p>{menu.cuisine} · ★ {menu.rating}
                {menu.dishes.length > 0 && ` · from ${Math.min(...menu.dishes.map((dish) => dish.eta_minutes))} min`}</p>
              <p>{profile.city} · open {menu.opens_at}–{menu.closes_at}</p>
            </div>
          </div>
          {!menu.is_open && <p className="error">Closed right now, so it cannot take orders.</p>}
          <DishCards avoid={profile.allergens} onAdd={onAdd}
            dishes={menuDishes.map((dish) => ({ ...dish, restaurant_name: menu.name }))} />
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
          {searching ? restaurants?.map((r) => (
            <section key={r.restaurant_id}>
              <div className="place">
                <h2>{r.name}</h2>
                <small>{r.cuisine} · ★ {r.rating} · from {r.eta_minutes} min</small>
                <button className="link" onClick={() => open(r.restaurant_id)}>Full menu</button>
              </div>
              <DishCards avoid={profile.allergens} onAdd={onAdd}
                dishes={r.matching_dishes.map((dish) => ({ ...dish, restaurant_name: r.name }))} />
            </section>
          )) : (
            <div className="places">
              {restaurants?.map((r) => (
                <button key={r.restaurant_id} className="place-card" onClick={() => open(r.restaurant_id)}>
                  <img src={photos[r.restaurant_id]} alt="" loading="lazy" />
                  <strong>{r.name}</strong>
                  <small>{r.cuisine}</small>
                  <small>★ {r.rating} · from {r.eta_minutes} min</small>
                </button>
              ))}
            </div>
          )}
        </>
      )}
    </div>
  );
}
