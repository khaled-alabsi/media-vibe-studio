# Bro UI dev mode

How you build a web page or app in this repository: Ahmad's way of doing UI development, which the owner asked every
agent to follow. Read it before you change what a page shows, and check your page against every line before you call
it done.

## Build an app with React and Mantine

**Trigger:** the page is an app (panels, dialogs, forms, drag and drop), not a single static page.

**Do:** use React with the Mantine UI library. Take Mantine's own parts (buttons, menus, dialogs, tabs, inputs) and
style them only through the theme.

**Never:** hand-make a menu, a dialog or a tab bar that Mantine already has.

**Why:** a hand-made part looks and behaves differently from the rest and has to be fixed again on every screen.

## Make every colour from one or two hues

**Do:**

1. Keep one theme file that holds one primary hue, and at most one second hue for accents.
2. Make every colour the page uses (backgrounds, text, borders, buttons) from those hues, so changing one value
   changes the whole look.
3. Give the page a light and a dark scheme, following the device's setting by default, with a switch the user can
   reach.

**Never:** write a colour by its code anywhere outside the theme file.

## Avoid the AI defaults

**Never** use any of these, in any page:

1. Violet, indigo or purple as the main colour, or purple to pink.
2. Gradients on backgrounds, buttons or text.
3. Glowing shadows, glass blur, soft neon borders.
4. Every box a rounded card with a thin border, or cards inside cards.
5. Status pills, dots and badges: "Saved", "Live", "Beta", a green dot, a count bubble.
6. Emoji or sparkle icons as decoration, a ✨ on an AI action.
7. A hero header: a big centred logo with a one-line slogan under it.
8. A dark navy or near-black scheme as the only scheme.
9. Grey text for everything secondary, with too little contrast to read.
10. Huge padding and empty space around tiny text.
11. Grids of same-size feature cards with an icon on top.
12. Inter as the font, or labels in letter-spaced small capitals.

Show a message only when something needs the user: a save that failed, a problem to fix. When everything works, the
page says nothing about it.

**Why:** these looks mark a page as machine-made and add noise the user has to read past.

## Fit every screen from 320 px wide

**Do:**

1. Treat 320 px as the smallest screen width.
2. Check every screen and every open menu and dialog at 320, 390, 768, 1100 and 1440 px, in the light and the dark
   scheme.
3. At phone widths, use a phone's browser (touch, the phone's screen size), not a narrow desktop window.

**Never:** let anything run off the side or need a sideways scroll.

## Check the page in a real browser

**Do:** open the page with the Playwright browser tool: click through the change, read the console for errors, take
screenshots at each width and look at them yourself. Back it with browser tests that run at a desktop size and on a
phone with touch.

**Why:** a page that passes tests written to its own expectations can still look broken on a real screen.
