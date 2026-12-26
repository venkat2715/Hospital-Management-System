import { useEffect, useState } from "react";
import { api } from "./api";
import Patients from "./Patients.jsx";
import Appointments from "./Appointments.jsx";
import Doctors from "./Doctors.jsx";
import { extraPages, Home } from "./Modules.jsx";

const base = import.meta.env.BASE_URL;
const pages = { home: Home, dashboard: extraPages.dashboard, patients: Patients, doctors: Doctors, appointments: Appointments, ...extraPages };
const pageFromUrl = () => {
  const name = window.location.pathname.slice(base.length).replace(/\/$/, "");
  return Object.hasOwn(pages, name) ? name : "home";
};

export default function App() {
  const [user, setUser] = useState(null);
  const [page, setPage] = useState(pageFromUrl);
  const [error, setError] = useState("");
  const [open, setOpen] = useState(() => window.innerWidth > 700);

  useEffect(() => {
    const onBack = () => setPage(pageFromUrl());
    window.addEventListener("popstate", onBack);
    return () => window.removeEventListener("popstate", onBack);
  }, []);

  useEffect(() => {
    const path = base + (user ? page : "login");
    if (window.location.pathname !== path) window.history.pushState(null, "", path);
  }, [user, page]);

  const loadUser = () =>
    api("me/").then(setUser).catch(() => sessionStorage.removeItem("token"));
  useEffect(() => { if (sessionStorage.getItem("token")) loadUser(); }, []);

  async function login(e) {
    e.preventDefault();
    setError("");
    try {
      const { token } = await api("login/", "POST", Object.fromEntries(new FormData(e.target)));
      sessionStorage.setItem("token", token);
      await loadUser();
    } catch (err) { setError(err.message); }
  }

  function logout() {
    sessionStorage.removeItem("token");
    setUser(null);
  }

  const Page = pages[page];

  if (!user)
    return (
      <main className="login">
        <h1>Hospital Management</h1>
        <form onSubmit={login}>
          <input name="username" placeholder="Username" required />
          <input name="password" type="password" placeholder="Password" required />
          <button>Log in</button>
        </form>
        <p className="error">{error}</p>
      </main>
    );

  const go = (name) => {
    setPage(name);
    if (window.innerWidth <= 700) setOpen(false);
  };

  return (
    <>
      <header>
        <button aria-label="Menu" aria-expanded={open} onClick={() => setOpen(!open)}>☰</button>
        <strong>Hospital Management System</strong>
        <span>{user.username} ({user.role})</span>
        <button onClick={logout}>Log out</button>
      </header>
      <div className="layout">
        {open && (
          <nav>
            {Object.keys(pages).filter((n) => n !== "staff" || user.role === "admin").map((name) => (
              <button key={name} className={name === page ? "active" : ""} onClick={() => go(name)}>
                {name[0].toUpperCase() + name.slice(1)}
              </button>
            ))}
          </nav>
        )}
        <main><Page user={user} go={go} /></main>
      </div>
    </>
  );
}
