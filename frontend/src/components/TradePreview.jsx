import { computePreview, MAX_ROSTER, MIN_ROSTER } from "../utils/trade.js";

function rowBreaksRules(capAfter, rosterAfter, cap) {
  return capAfter > cap || rosterAfter < MIN_ROSTER || rosterAfter > MAX_ROSTER;
}

export default function TradePreview({ userTeam, rivalName, rivalTeam, cap, give, receive }) {
  const preview = computePreview(userTeam, rivalTeam, give, receive);
  const userOver = rowBreaksRules(preview.userCapAfter, preview.userRosterAfter, cap);
  const rivalOver = rowBreaksRules(preview.rivalCapAfter, preview.rivalRosterAfter, cap);

  return (
    <div className="trade-preview">
      <div className={`preview-row ${userOver ? "preview-row-over" : ""}`}>
        Your Team: ${preview.userCapAfter.toFixed(1)}M / ${cap.toFixed(1)}M · {preview.userRosterAfter} players
      </div>
      <div className={`preview-row ${rivalOver ? "preview-row-over" : ""}`}>
        {rivalName}: ${preview.rivalCapAfter.toFixed(1)}M / ${cap.toFixed(1)}M · {preview.rivalRosterAfter} players
      </div>
    </div>
  );
}
