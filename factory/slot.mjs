/*
 * slot.mjs — which posting slot this run is for, as an exact instant.
 *
 * GitHub's scheduler starts our runs three to five hours late (measured over
 * the last few weeks), so a cron line can no longer BE the posting time. Each
 * cron now fires SLOT_LEAD before its slot; the render happens whenever GitHub
 * gets round to it, and the post waits for the slot. The slot is the most
 * recent instant matching the cron's hh:mm, plus the lead. Delays under a day
 * are handled; a manual run gets "now".
 *
 *   node factory/slot.mjs "<cron expression>"   -> prints an ISO instant
 */
export const SLOT_LEAD_MS = 5.5 * 3600 * 1000;

export function slotFor(cron, now = new Date()) {
  const m = /^(\d+)\s+(\d+)\s/.exec(String(cron || '').trim());
  if (!m) return now;
  const nominal = new Date(Date.UTC(now.getUTCFullYear(), now.getUTCMonth(), now.getUTCDate(), +m[2], +m[1]));
  if (nominal > now) nominal.setUTCDate(nominal.getUTCDate() - 1);
  return new Date(nominal.getTime() + SLOT_LEAD_MS);
}

/** Three films a day, at 09:00, 13:00 and 20:00 in India. */
export const SLOTS = ['03:30', '07:30', '14:30'];
// Not long before the slot, so a better film finished that afternoon can still have it.
const LATE_MS = 2 * 3600e3, TAKEN_MS = 90 * 60e3, EARLY_MS = 3600e3;

/** The first slot nobody has filled. One missed by up to two hours still counts; one too far off to wait for is early. */
export function nextSlot(history, now = new Date()) {
  const taken = history.map((h) => Date.parse(h.publishedAt)).filter(Boolean);
  for (const day of [0, 1, 2]) for (const at of SLOTS) {
    const slot = new Date(`${new Date(+now + day * 864e5).toISOString().slice(0, 10)}T${at}:00Z`);
    if (slot - now > -LATE_MS && !taken.some((t) => Math.abs(t - slot) < TAKEN_MS)) return { slot, early: slot - now > EARLY_MS };
  }
  throw new Error('no free slot in three days');
}

if (import.meta.url === `file://${process.argv[1]}`) console.log(slotFor(process.argv[2]).toISOString());
