// Seconds a tool draws as minutes and seconds ("05:00" on a countdown): their box shows and takes them so too, the content keeps the number. A contract
// says it on the box or on the place of an action: `shown_as: "minutes_seconds"`.

const MINUTES_A_DAY = 24 * 60;

const writeTwo = (number) => String(number).padStart(2, "0");

// Does this box of the content, or this place of an action, take minutes and seconds?
export const isTimeBox = (schema) => schema?.shown_as === "minutes_seconds";

// Give me the seconds as the picture writes them: 300 is "05:00", 3725 is "62:05", 59.5 is "00:59.5".
export function sayTime(seconds) {
  const whole = Math.floor(seconds);
  const rest = Math.round((seconds - whole) * 100) / 100;
  return `${writeTwo(Math.floor(whole / 60))}:${writeTwo(whole % 60)}${rest > 0 ? String(rest).slice(1) : ""}`;
}

// Give me the seconds a typed time means: "5:00" is 300, "1:02:05" is 3725, a bare "90" is 90 seconds; null for a text that is no time (yet).
export function readTime(text) {
  const found = /^(?:(?:(\d+):)?(\d+):)?(\d+(?:\.\d+)?)$/.exec(String(text).trim());
  if (!found) {
    return null;
  }
  const [hours, minutes, seconds] = found.slice(1).map((part) => Number(part ?? 0));
  const isPastSixty = (found[2] !== undefined && seconds >= 60) || (found[1] !== undefined && minutes >= 60);
  return isPastSixty ? null : hours * 3600 + minutes * 60 + seconds;
}

// Give me why a typed text changed nothing, for the note, or "" while it is a time or on its way to one ("5:").
export function sayNotTime(text, seconds) {
  const typed = String(text).trim();
  return readTime(typed) !== null || /^[\d:.]*$/.test(typed) ? "" : `“${typed.slice(0, 24)}” is no time. Write minutes and seconds such as 5:00. It stays ${sayTime(seconds ?? 0)}.`;
}

// Give me the time a new action of a clock runs to, going on from the one shown before it (`last`, else the `start`): `by` more minutes of the day for a
// time such as "09:00", `by` more seconds for a number, or the end `to`, from which it goes to the start again. undefined where nothing is shown yet.
export function findNextTime(rule, start, last) {
  const shown = last ?? start;
  if (typeof shown === "number") {
    return rule.to === undefined ? shown + rule.by : shown === rule.to ? start : rule.to;
  }
  const [hours, minutes] = /^\d{1,2}:\d{2}$/.test(shown ?? "") ? shown.split(":").map(Number) : [];
  if (hours === undefined) {
    return undefined;
  }
  const next = (hours * 60 + minutes + rule.by) % MINUTES_A_DAY;
  return `${writeTwo(Math.floor(next / 60))}:${writeTwo(next % 60)}`;
}
