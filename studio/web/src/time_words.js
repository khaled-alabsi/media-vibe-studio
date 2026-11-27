// Time as a person says it: how long ago something changed.

const MINUTE_SECONDS = 60;
const HOUR_SECONDS = 3600;
const DAY_SECONDS = 86400;
const WEEKS_AS_DAYS = 30;     // after this many days a date is clearer than a count

const plural = (count, unit) => `${count} ${unit}${count === 1 ? "" : "s"} ago`;

// Give me "just now", "5 minutes ago", "3 hours ago", "2 days ago", or the date, for a time written as ISO text.
export function sayChangedAgo(isoText, now = Date.now()) {
  const seconds = Math.max(0, Math.round((now - new Date(isoText).getTime()) / 1000));
  if (Number.isNaN(seconds)) {
    return "";
  }
  if (seconds < MINUTE_SECONDS) {
    return "just now";
  }
  if (seconds < HOUR_SECONDS) {
    return plural(Math.floor(seconds / MINUTE_SECONDS), "minute");
  }
  if (seconds < DAY_SECONDS) {
    return plural(Math.floor(seconds / HOUR_SECONDS), "hour");
  }
  if (seconds < WEEKS_AS_DAYS * DAY_SECONDS) {
    return plural(Math.floor(seconds / DAY_SECONDS), "day");
  }
  return `on ${new Date(isoText).toLocaleDateString("en", {day: "numeric", month: "short", year: "numeric"})}`;
}
