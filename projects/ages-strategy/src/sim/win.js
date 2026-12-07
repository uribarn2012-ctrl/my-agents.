// End of the game. Pure: reads the state, changes nothing. Only province ownership counts -
// titles, gold and armies never decide a win.

export const DEFAULT_WIN_PERCENT = 40;

/**
 * - winner: the real state (not rebels/invaders) holding at least options.winPercent of the land provinces.
 * - playerDefeated: the player's state holds no province (or is eliminated / missing).
 * @returns {{over:boolean, winner?:string, playerDefeated?:boolean}}
 */
export function checkEnd(state) {
  const counts = {};
  let land = 0;
  for (const p of Object.values(state.provinces)) {
    if (p.terrain === 'sea') continue;
    land += 1;
    if (p.owner) counts[p.owner] = (counts[p.owner] || 0) + 1;
  }
  const percent = state.options?.winPercent ?? DEFAULT_WIN_PERCENT;

  let winner = null;
  for (const id of Object.keys(counts).sort()) {
    const st = state.states[id];
    if (!st || st.pseudo || st.eliminated) continue;
    if (land === 0 || counts[id] * 100 < percent * land) continue;
    if (winner === null || counts[id] > counts[winner]) winner = id; // most land; ties go to the first id
  }

  const playerId = state.options?.playerStateId ?? null;
  const playerDefeated = playerId !== null
    && (!state.states[playerId] || !!state.states[playerId].eliminated || !counts[playerId]);

  const result = { over: winner !== null || playerDefeated };
  if (winner !== null) result.winner = winner;
  if (playerDefeated) result.playerDefeated = true;
  return result;
}
