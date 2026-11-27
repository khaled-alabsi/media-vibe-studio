// The studio's logo: a flat mark (an M and a play triangle on a square) in the theme's primary colour, and the name.
import {Text} from "@mantine/core";

export function LogoMark({size = 32}) {
  return (
    <svg className="logo-mark" viewBox="0 0 64 64" width={size} height={size} aria-hidden="true" focusable="false">
      <rect x="2" y="2" width="60" height="60" rx="12" fill="var(--mantine-primary-color-filled)" />
      <path d="M14 46V18l9 14 9-14v28" fill="none" stroke="var(--mantine-color-white)" strokeWidth="5"
            strokeLinecap="round" strokeLinejoin="round" />
      <path d="M38 22l14 10-14 10z" fill="var(--mantine-color-white)" />
    </svg>
  );
}

// `size` is the mark's width in pixels; the name grows with it.
export function Logo({size = 36}) {
  return (
    <div className="logo" role="img" aria-label="Media Vibe Studio">
      <LogoMark size={size} />
      <div className="logo-words" aria-hidden="true">
        <Text fw={700} fz={size >= 48 ? "xl" : "lg"} lh={1.1}>Media Vibe Studio</Text>
        <Text fz="xs" c="dimmed" lh={1.1}>MVS</Text>
      </div>
    </div>
  );
}
