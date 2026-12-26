// What visitors see before logging in.
import Slideshow from "./Slideshow.jsx";
import Cravings from "./Cravings.jsx";

export default function HomePage({ onStart }) {
  return (
    <div className="home">
      <main>
        <Slideshow />
        <div className="start">
          <p>Food ordering by chat, in Bengaluru, Mumbai, Delhi, Hyderabad, Chennai and Pune.</p>
          <button className="primary" onClick={() => onStart("signup")}>Create account</button>
        </div>
        <Cravings onPick={() => onStart("signup")} />
      </main>

      <footer>
        Allergy checks use the allergens each restaurant lists. For a severe allergy, also tell the restaurant.
      </footer>
    </div>
  );
}
