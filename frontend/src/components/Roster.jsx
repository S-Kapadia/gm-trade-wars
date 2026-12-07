function groupPicksByYear(picks) {
  const byYear = {};
  for (const pick of picks) {
    const parts = pick.split(" ");
    const round = parts[parts.length - 1];
    const year = parts[parts.length - 2];
    if (!byYear[year]) byYear[year] = [];
    byYear[year].push(round);
  }
  return Object.keys(byYear)
    .sort()
    .map((year) => ({
      year,
      rounds: byYear[year].sort((a, b) => parseInt(a, 10) - parseInt(b, 10)),
    }));
}

export default function Roster({ title, team, cap }) {
  if (!team) return null;

  const capUsed = team.players.reduce((sum, p) => sum + p.cap_hit, 0);
  const capPct = Math.min(100, (capUsed / cap) * 100);
  const overCap = capUsed > cap;
  const picksByYear = groupPicksByYear(team.picks);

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
            <th>Pot</th>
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
              <td className="num">{p.potential}</td>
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
        {picksByYear.map(({ year, rounds }) => (
          <div className="picks-year-row" key={year}>
            <span className="picks-year">{year}</span>
            <span className="picks-rounds">{rounds.join(", ")}</span>
          </div>
        ))}
      </div>
    </div>
  );
}
