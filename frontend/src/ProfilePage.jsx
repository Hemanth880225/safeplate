import { useEffect, useState } from "react";
import { api } from "./api.js";
import ProfileFields, { toProfileBody } from "./ProfileFields.jsx";

export default function ProfilePage() {
  const [profile, setProfile] = useState(null);
  const [note, setNote] = useState("");

  // Runs once, when the page first appears.
  useEffect(() => {
    api("/api/profile").then(setProfile).catch((e) => setNote(e.message));
  }, []);

  async function save(event) {
    event.preventDefault();
    try {
      setProfile(await api("/api/profile", "PUT", toProfileBody(profile)));
      setNote("Saved.");
    } catch (problem) {
      setNote(problem.message);
    }
  }

  if (!profile) return <main className="card">{note || "Loading..."}</main>;

  return (
    <main className="card">
      <h2>My profile</h2>
      <form onSubmit={save}>
        <ProfileFields profile={profile} onChange={(p) => { setProfile(p); setNote(""); }} />
        {note && <p role="status">{note}</p>}
        <button className="primary">Save</button>
      </form>
    </main>
  );
}
