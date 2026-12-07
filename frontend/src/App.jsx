import { useEffect, useState } from "react";
import { API_BASE } from "./config.js";
import Roster from "./components/Roster.jsx";
import Chat from "./components/Chat.jsx";
import CounterCard from "./components/CounterCard.jsx";
import "./App.css";

const RIVALS = ["Saskatoon", "Quebec", "Hartford"];
const USER_TEAM = "Your Team";

let nextId = 1;
function makeMessage(role, text) {
  return { id: nextId++, role, text };
}

export default function App() {
  const [league, setLeague] = useState(null);
  const [selectedRival, setSelectedRival] = useState(RIVALS[0]);
  const [messages, setMessages] = useState([]);
  const [pendingCounter, setPendingCounter] = useState(null);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    fetchLeague();
  }, []);

  function fetchLeague() {
    return fetch(`${API_BASE}/league`)
      .then((res) => res.json())
      .then(setLeague);
  }

  function handleRivalChange(e) {
    setSelectedRival(e.target.value);
    setMessages([]);
    setPendingCounter(null);
  }

  async function handleSendOffer(text) {
    setMessages((prev) => [...prev, makeMessage("user", text)]);
    setLoading(true);
    try {
      const res = await fetch(`${API_BASE}/offer`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ rival: selectedRival, text }),
      });
      const data = await res.json();
      applyEngineResult(data);
    } finally {
      setLoading(false);
    }
  }

  async function respond(choice) {
    setLoading(true);
    try {
      const res = await fetch(`${API_BASE}/respond`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ rival: selectedRival, choice }),
      });
      const data = await res.json();
      setPendingCounter(null);
      applyEngineResult(data, { isRespond: true });
    } finally {
      setLoading(false);
    }
  }

  function applyEngineResult(data, { isRespond = false } = {}) {
    const { outcome, message, errors } = data;

    if (outcome === "invalid") {
      setMessages((prev) => [
        ...prev,
        ...errors.map((err) => makeMessage("system", err)),
      ]);
      return;
    }

    if (message) {
      setMessages((prev) => [...prev, makeMessage("rival", message)]);
    }

    if (outcome === "counter" && !isRespond) {
      setPendingCounter({ give: data.give, receive: data.receive });
    } else if (outcome === "traded") {
      setMessages((prev) => [...prev, makeMessage("system", "Trade complete!")]);
      fetchLeague();
    } else if (outcome === "declined") {
      setMessages((prev) => [...prev, makeMessage("system", "You walked away.")]);
    } else if (outcome === "reject") {
      // rival dialogue already appended above
    }
  }

  async function handleReset() {
    setLoading(true);
    try {
      await fetch(`${API_BASE}/reset`, { method: "POST" });
      await fetchLeague();
      setMessages([]);
      setPendingCounter(null);
    } finally {
      setLoading(false);
    }
  }

  if (!league) {
    return <div className="app-loading">Loading league...</div>;
  }

  return (
    <div className="app">
      <aside className="sidebar">
        <h1 className="brand">GM Trade Wars</h1>
        <button className="btn-reset" onClick={handleReset} disabled={loading}>
          Reset League
        </button>

        <Roster title={USER_TEAM} team={league.teams[USER_TEAM]} cap={league.cap} />

        <div className="rival-select-row">
          <label htmlFor="rival-select">Rival GM</label>
          <select id="rival-select" value={selectedRival} onChange={handleRivalChange}>
            {RIVALS.map((r) => (
              <option key={r} value={r}>
                {r}
              </option>
            ))}
          </select>
        </div>

        <Roster title={selectedRival} team={league.teams[selectedRival]} cap={league.cap} />
      </aside>

      <main className="main">
        <Chat
          messages={messages}
          loading={loading}
          disabled={loading || pendingCounter !== null}
          onSendOffer={handleSendOffer}
        />
        {pendingCounter && (
          <CounterCard
            give={pendingCounter.give}
            receive={pendingCounter.receive}
            loading={loading}
            onAccept={() => respond("accept")}
            onDecline={() => respond("decline")}
          />
        )}
      </main>
    </div>
  );
}
