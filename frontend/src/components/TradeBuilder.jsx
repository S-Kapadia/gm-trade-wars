import AssetChip from "./AssetChip.jsx";
import { capUsed, formatPersona, groupPicksByYear } from "../utils/trade.js";

function BuilderSide({ heading, team, cap, side, selected, onToggle, disabled }) {
  const picksByYear = groupPicksByYear(team.picks);

  return (
    <div className="builder-side">
      <div className="builder-side-header">
        <h3>{heading}</h3>
        <span className="builder-side-summary">
          ${capUsed(team).toFixed(1)}M / ${cap.toFixed(1)}M · {team.players.length} players
        </span>
      </div>

      <div className="chip-grid">
        {team.players.map((p) => (
          <AssetChip
            key={p.name}
            variant="player"
            selected={selected.includes(p.name)}
            disabled={disabled}
            onClick={() => onToggle(side, p.name)}
          >
            <span className="chip-name">{p.name}</span>
            <span className="chip-meta">
              {p.pos} · {p.age} · {p.rating}/{p.potential} OVR/POT · ${p.cap_hit.toFixed(1)}M
            </span>
          </AssetChip>
        ))}
      </div>

      <div className="picks-groups">
        {picksByYear.map(({ year, picks }) => (
          <details className="picks-year-group" key={year}>
            <summary>
              {year} ({picks.length})
            </summary>
            <div className="chip-grid chip-grid-picks">
              {picks.map((pick) => (
                <AssetChip
                  key={pick.full}
                  variant="pick"
                  selected={selected.includes(pick.full)}
                  disabled={disabled}
                  onClick={() => onToggle(side, pick.full)}
                >
                  {pick.round}
                </AssetChip>
              ))}
            </div>
          </details>
        ))}
      </div>
    </div>
  );
}

export default function TradeBuilder({ userTeam, rivalName, rivalTeam, cap, give, receive, onToggle, disabled }) {
  return (
    <div className="builder-columns">
      <BuilderSide
        heading="You Send"
        team={userTeam}
        cap={cap}
        side="give"
        selected={give}
        onToggle={onToggle}
        disabled={disabled}
      />
      <BuilderSide
        heading={`You Receive — ${rivalName} (${formatPersona(rivalTeam.gm_persona)})`}
        team={rivalTeam}
        cap={cap}
        side="receive"
        selected={receive}
        onToggle={onToggle}
        disabled={disabled}
      />
    </div>
  );
}
