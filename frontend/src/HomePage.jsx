// What visitors see before logging in.
import Logo from "./Logo.jsx";
import Slideshow from "./Slideshow.jsx";
import HomeSections from "./HomeSections.jsx";

export default function HomePage({ onStart }) {
  return (
    <div className="home">
      <header>
        <Logo />
        <button onClick={() => onStart("login")}>Log in</button>
      </header>

      <main>
        <Slideshow />
        <div className="start">
          <p>Food ordering by chat, in Bengaluru, Mumbai, Delhi, Hyderabad, Chennai and Pune.</p>
          <button className="primary" onClick={() => onStart("signup")}>Create account</button>
        </div>
        <HomeSections onJoin={() => onStart("signup")} />
      </main>

      <footer>
        Allergy checks use the allergens each restaurant lists. For a severe allergy, also tell the restaurant.
      </footer>
    </div>
  );
}
