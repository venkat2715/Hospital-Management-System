import { useEffect, useState } from "react";
import { api } from "./api";

const label = (s) => s.replaceAll("_", " ");
const FRONT = ["admin", "receptionist"], ALL = [...FRONT, "doctor"];

function Resource({ user, title, path, columns, fields = [], write = FRONT, actions = [] }) {
  const [rows, setRows] = useState([]);
  const [options, setOptions] = useState({});
  const [message, setMessage] = useState("");
  const allowed = write.includes(user.role);
  const load = () => api(path + "/").then((d) => setRows(d.results)).catch((e) => setMessage(e.message));

  useEffect(() => {
    load();
    fields.filter((f) => f[1] === "from").forEach(([name, , source]) =>
      api(source + "/").then((d) => setOptions((o) => ({ ...o, [name]: d.results }))).catch(() => {}));
  }, [path]);

  async function run(job) {
    try { await job(); setMessage("Saved"); load(); }
    catch (e) { setMessage(e.message); }
  }

  function add(e) {
    e.preventDefault();
    const form = e.target;
    const body = Object.fromEntries([...new FormData(form)].filter(([, v]) => v !== ""));
    run(async () => { await api(path + "/", "POST", body); form.reset(); });
  }

  return (
    <>
      <h2>{title}</h2>
      {allowed && fields.length > 0 && (
        <form onSubmit={add}>
          {fields.map(([name, type = "text", extra]) => (
            <label key={name}>
              {label(name)}
              {type === "from" || type === "choice" ? (
                <select name={name} required={name !== "patient" || path !== "beds"}>
                  <option value="">Choose</option>
                  {type === "choice"
                    ? extra.map((v) => <option key={v}>{v}</option>)
                    : (options[name] || []).map((o) => (
                        <option key={o.id} value={o.id}>{o.name || `${o.patient_name} #${o.id} (${o.status})`}</option>
                      ))}
                </select>
              ) : (
                <input name={name} type={type} required={!["phone", "result", "prescription"].includes(name)} />
              )}
            </label>
          ))}
          <button>Add</button>
        </form>
      )}
      <p role="status">{message}</p>
      <div className="scroll">
        <table>
          <thead><tr>{columns.map((c) => <th key={c}>{label(c)}</th>)}<th></th></tr></thead>
          <tbody>
            {rows.map((r) => (
              <tr key={r.id}>
                {columns.map((c) => <td key={c}>{String(r[c] ?? "-")}</td>)}
                <td>
                  {allowed && actions.map(([text, job]) => (
                    <button key={text} onClick={() => run(() => job(r))}>{text}</button>
                  ))}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </>
  );
}

function Summary({ title }) {
  const [data, setData] = useState({});
  useEffect(() => { api("summary/").then(setData).catch(() => {}); }, []);
  return (
    <>
      <h2>{title}</h2>
      <div className="cards">
        {Object.entries(data).map(([k, v]) => <div key={k}><b>{v}</b>{label(k)}</div>)}
      </div>
    </>
  );
}

const tiles = [
  ["patients", "🧑", "Register and search patients"], ["doctors", "🩺", "Doctors and fees"],
  ["appointments", "📅", "Book and cancel visits"], ["billing", "💳", "Bills and payments"],
  ["pharmacy", "💊", "Medicine stock"], ["laboratory", "🧪", "Tests and results"],
  ["emergency", "🚑", "Urgent cases"], ["beds", "🛏️", "Wards and beds"],
];

export function Home({ user, go }) {
  return (
    <>
      <section className="hero">
        <h1>Welcome, {user.username}</h1>
        <p>Manage patients, appointments and hospital services in one place.</p>
      </section>
      <div className="cards">
        {tiles.map(([name, icon, text]) => (
          <button key={name} className="tile" onClick={() => go(name)}>
            <b>{icon}</b><strong>{name[0].toUpperCase() + name.slice(1)}</strong><span>{text}</span>
          </button>
        ))}
      </div>
    </>
  );
}

const page = (props) => ({ user }) => <Resource key={props.path} user={user} {...props} />;
const patient = ["patient", "from", "patients"];

export const extraPages = {
  dashboard: () => <Summary title="Dashboard" />,
  consultations: page({ title: "Consultations", path: "consultations", write: ["doctor"],
    columns: ["appointment", "diagnosis", "prescription"],
    fields: [["appointment", "from", "appointments"], ["diagnosis"], ["prescription"]] }),
  billing: page({ title: "Billing", path: "bills", columns: ["appointment", "amount", "paid"],
    fields: [["appointment", "from", "appointments"]],
    actions: [["Mark paid", (r) => api(`bills/${r.id}/pay/`, "POST")]] }),
  pharmacy: page({ title: "Pharmacy", path: "medicines", columns: ["name", "stock", "price"],
    fields: [["name"], ["stock", "number"], ["price", "number"]],
    actions: [["Dispense 1", (r) => api(`medicines/${r.id}/dispense/`, "POST")]] }),
  laboratory: page({ title: "Laboratory", path: "labtests", write: ALL, columns: ["patient", "test_name", "result"],
    fields: [patient, ["test_name"], ["result"]] }),
  emergency: page({ title: "Emergency", path: "emergencies",
    columns: ["patient_name", "phone", "severity", "condition", "resolved"],
    fields: [["patient_name"], ["phone"], ["severity", "choice", ["critical", "serious", "stable"]], ["condition"]],
    actions: [["Resolve", (r) => api(`emergencies/${r.id}/`, "PATCH", { resolved: true })]] }),
  beds: page({ title: "Bed Management", path: "beds", columns: ["ward", "number", "patient"],
    fields: [["ward"], ["number", "number"], patient],
    actions: [["Free bed", (r) => api(`beds/${r.id}/`, "PATCH", { patient: null })]] }),
  notifications: page({ title: "Notifications", path: "notifications", write: ["admin"],
    columns: ["message", "created_at"], fields: [["message"]] }),
  staff: page({ title: "Staff", path: "staff", write: [], columns: ["username", "role", "is_active"] }),
  reports: () => <Summary title="Reports and Analytics" />,
};
