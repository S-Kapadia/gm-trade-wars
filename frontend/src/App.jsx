import { useEffect, useState } from "react";
import { API_BASE } from "./config.js";
import Chat from "./components/Chat.jsx";
import CounterCard from "./components/CounterCard.jsx";
import TradeBuilder from "./components/TradeBuilder.jsx";
import TradePreview from "./components/TradePreview.jsx";
import TextFallback from "./components/TextFallback.jsx";
import { breaksRules, computePreview, formatOfferMessage, formatPersona } from "./utils/trade.js";
import "./App.css";

const USER_TEAM = "Your Team";

let nextId = 1;
function makeMessage(role, text) {
  return { id: nextId++, role, text };
}

export default function App() {
  const [league, setLeague] = useState(null);
  const [selectedRival, setSelectedRival] = useState(null);
  const [messages, setMessages] = useState([]);
  const [pendingCounter, setPendingCounter] = useState(null);
  const [loading, setLoading] = useState(false);
  const [give, setGive] = useState([]);
  const [receive, setReceive] = useState([]);

  const rivalNames = league
    ? Object.keys(league.teams)
        .filter((name) => name !== USER_TEAM)
        .sort()
    : [];

  useEffect(() => {
    fetchLeague();
  }, []);

  useEffect(() => {
    if (league && selectedRival === null) {
      setSelectedRival(rivalNames[0]);
    }
  }, [league]);

  function fetchLeague() {
    return fetch(`${API_BASE}/league`)
      .then((res) => res.json())
      .then(setLeague);
  }

  function handleRivalChange(e) {
    setSelectedRival(e.target.value);
    setMessages([]);
    setPendingCounter(null);
    setGive([]);
    setReceive([]);
  }

  function toggleAsset(side, name) {
    const setter = side === "give" ? setGive : setReceive;
    setter((prev) => (prev.includes(name) ? prev.filter((n) => n !== name) : [...prev, name]));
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

  async function handleProposeTrade() {
    setMessages((prev) => [...prev, makeMessage("user", formatOfferMessage(give, receive))]);
    setLoading(true);
    try {
      const res = await fetch(`${API_BASE}/offer`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ rival: selectedRival, give, receive }),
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
      setGive(data.give);
      setReceive(data.receive);
      return;
    }

    setGive([]);
    setReceive([]);

    if (outcome === "traded") {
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
      setGive([]);
      setReceive([]);
    } finally {
      setLoading(false);
    }
  }

  if (!league || !selectedRival) {
    return <div className="app-loading">Loading league...</div>;
  }

  const userTeam = league.teams[USER_TEAM];
  const rivalTeam = league.teams[selectedRival];
  const preview = computePreview(userTeam, rivalTeam, give, receive);
  const tradeBreaksRules = breaksRules(preview, league.cap);
  const builderDisabled = loading || pendingCounter !== null;

  return (
    <div className="app">
      <aside className="sidebar">
        <h1 className="brand">GM Trade Wars</h1>
        <button className="btn-reset" onClick={handleReset} disabled={loading}>
          Reset League
        </button>
      </aside>

      <main className="main">
        <section className="trade-panel">
          <div className="rival-select-row">
            <label htmlFor="rival-select">Rival GM</label>
            <select id="rival-select" value={selectedRival || ""} onChange={handleRivalChange}>
              {rivalNames.map((name) => (
                <option key={name} value={name}>
                  {name} ({formatPersona(league.teams[name].gm_persona)})
                </option>
              ))}
            </select>
          </div>

          <TradeBuilder
            userTeam={userTeam}
            rivalName={selectedRival}
            rivalTeam={rivalTeam}
            cap={league.cap}
            give={give}
            receive={receive}
            onToggle={toggleAsset}
            disabled={builderDisabled}
          />

          <TradePreview
            userTeam={userTeam}
            rivalName={selectedRival}
            rivalTeam={rivalTeam}
            cap={league.cap}
            give={give}
            receive={receive}
          />

          <button
            className="btn-propose"
            disabled={builderDisabled || give.length === 0 || receive.length === 0 || tradeBreaksRules}
            onClick={handleProposeTrade}
          >
            Propose Trade
          </button>
          {tradeBreaksRules && give.length > 0 && receive.length > 0 && (
            <div className="propose-hint">This trade breaks cap or roster rules</div>
          )}

          <TextFallback disabled={builderDisabled} onSendOffer={handleSendOffer} />
        </section>

        <section className="chat-panel">
          <Chat messages={messages} loading={loading} />
          {pendingCounter && (
            <CounterCard
              give={pendingCounter.give}
              receive={pendingCounter.receive}
              loading={loading}
              onAccept={() => respond("accept")}
              onDecline={() => respond("decline")}
            />
          )}
        </section>
      </main>
    </div>
  );
}
