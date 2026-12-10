export function formatPersona(persona) {
  return persona
    .split("_")
    .map((word) => word[0].toUpperCase() + word.slice(1))
    .join(" ");
}

export const MIN_ROSTER = 6;
export const MAX_ROSTER = 12;

export function capUsed(team) {
  return team.players.reduce((sum, p) => sum + p.cap_hit, 0);
}

export function groupPicksByYear(picks) {
  const byYear = {};
  for (const pick of picks) {
    const parts = pick.split(" ");
    const round = parts[parts.length - 1];
    const year = parts[parts.length - 2];
    if (!byYear[year]) byYear[year] = [];
    byYear[year].push({ round, full: pick });
  }
  return Object.keys(byYear)
    .sort()
    .map((year) => ({
      year,
      picks: byYear[year].sort((a, b) => parseInt(a.round, 10) - parseInt(b.round, 10)),
    }));
}

export function computePreview(userTeam, rivalTeam, give, receive) {
  const giveSet = new Set(give);
  const receiveSet = new Set(receive);
  const givePlayers = userTeam.players.filter((p) => giveSet.has(p.name));
  const receivePlayers = rivalTeam.players.filter((p) => receiveSet.has(p.name));
  const giveCap = givePlayers.reduce((s, p) => s + p.cap_hit, 0);
  const receiveCap = receivePlayers.reduce((s, p) => s + p.cap_hit, 0);

  return {
    userCapAfter: capUsed(userTeam) - giveCap + receiveCap,
    rivalCapAfter: capUsed(rivalTeam) - receiveCap + giveCap,
    userRosterAfter: userTeam.players.length - givePlayers.length + receivePlayers.length,
    rivalRosterAfter: rivalTeam.players.length - receivePlayers.length + givePlayers.length,
  };
}

export function breaksRules(preview, cap) {
  return (
    preview.userCapAfter > cap ||
    preview.rivalCapAfter > cap ||
    preview.userRosterAfter < MIN_ROSTER ||
    preview.userRosterAfter > MAX_ROSTER ||
    preview.rivalRosterAfter < MIN_ROSTER ||
    preview.rivalRosterAfter > MAX_ROSTER
  );
}

export function formatOfferMessage(give, receive) {
  return `You offered ${give.join(", ")} for ${receive.join(", ")}`;
}
