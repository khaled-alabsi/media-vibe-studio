// Turns numbers and states into what a person reads.
export function describeLength(seconds) {
  const whole = Math.round(seconds);
  return `${Math.floor(whole / 60)}:${String(whole % 60).padStart(2, "0")}`;
}

// "40 seconds", "3 min 20 s", "1 h 5 min"
export function describeDuration(seconds) {
  const whole = Math.max(0, Math.round(seconds));
  if (whole < 60) return `${whole} seconds`;
  if (whole < 3600) return `${Math.floor(whole / 60)} min ${whole % 60} s`;
  return `${Math.floor(whole / 3600)} h ${Math.floor((whole % 3600) / 60)} min`;
}

export function describeDay(seconds, now = Date.now()) {
  const day = new Date(seconds * 1000);
  const time = day.toLocaleTimeString([], {hour: "2-digit", minute: "2-digit"});
  return day.toDateString() === new Date(now).toDateString() ? `today ${time}` : `${day.toLocaleDateString()} ${time}`;
}

// What an open item does now, in one or two sentences. `earlierList` holds the finished ones like it: the last of them says how long to expect
export function describeWork(item, verb, now, earlierList) {
  if (item.reason) return item.reason;
  if (item.status === "waiting") return "It is about to start.";
  const last = earlierList.find((earlier) => earlier.workStartedAt && earlier.endedAt);
  const expected = last ? ` The last one took ${describeDuration(last.endedAt - last.workStartedAt)}.` : "";
  return `${verb} for ${describeDuration(now - (item.workStartedAt ?? item.sentAt ?? now))}.${expected}`;
}
