export default function Roster({ title, team, cap }) {
  if (!team) return null;

  const capUsed = team.players.reduce((sum, p) => sum + p.cap_hit, 0);
  const capPct = Math.min(100, (capUsed / cap) * 100);
  const overCap = capUsed > cap;

  return (
    <div className="roster">
      <h2 className="roster-title">{title}</h2>

      <table className="roster-table">
        <thead>
          <tr>
            <th>Name</th>
            <th>Pos</th>
            <th>Age</th>
            <th>Cap Hit</th>
            <th>Rtg</th>
          </tr>
        </thead>
        <tbody>
          {team.players.map((p) => (
            <tr key={p.name}>
              <td>{p.name}</td>
              <td>{p.pos}</td>
              <td className="num">{p.age}</td>
              <td className="num">${p.cap_hit.toFixed(1)}M</td>
              <td className="num">{p.rating}</td>
            </tr>
          ))}
        </tbody>
      </table>

      <div className={`cap-bar ${overCap ? "cap-bar-over" : ""}`}>
        <div className="cap-bar-fill" style={{ width: `${capPct}%` }} />
      </div>
      <div className="cap-label num">
        ${capUsed.toFixed(1)}M / ${cap.toFixed(1)}M
      </div>

      <div className="picks-list">
        <h3>Draft Picks</h3>
        <ul>
          {team.picks.map((pick) => (
            <li key={pick}>{pick}</li>
          ))}
        </ul>
      </div>
    </div>
  );
}
