# Court Rotation

A web app for pickup or team basketball. It tracks who is on the court and who is waiting, times everyone, and suggests subs that even out playing time.
It runs on any phone browser, needs no Mac to build, and works with no Wi-Fi or signal once it has been opened one time.

## What it does

- **Players tab:** type names (one per line or with commas). Tap **Here / Not here** for who showed up today. Names are kept for next time.
- **Court tab:** big game clock with Start / Pause. On-court and waiting players, each with total time played and how long they've been in (or waiting).
- **Suggested subs:** takes out whoever has played the most and puts in whoever has played the least. It won't pull someone who just went in (default 2 min minimum), and it only suggests a swap when it makes time more even. Tap **Make these subs**, or tap one player on court and one waiting to swap by hand. **Undo** fixes a mistake.
- **Injured or sitting out:** tap **⋯** on any player (on court or waiting) and pick *Injured*, *Doesn't want to play*, *Left for the day* or *Change name*. They come out of the rotation right away and the app suggests who fills the open spot. Their time so far is kept. They show under **Sitting out** with a **Put back in** button. The Players tab has the same choices in a dropdown for each name.
- **Sub reminder:** every 4 minutes of game time (changeable), a banner, beep and vibration.
- **Stats tab:** played time, % of an even share, times in, times out, time waited, plus a timed log of every sub. Share as text or download a CSV.
- **Settings:** players on court (5 by default, set 3 for 3-on-3), reminder interval, minimum time in, most subs at once, end game / start next, clear the day.

## Saving and offline

- Everything is saved on the phone after every tap. Reloading, closing the tab or restarting the phone loses nothing. The game clock keeps running while the page is closed.
- Data stays on that one device. Nothing is sent anywhere.
- `sw.js` caches the app so it opens with no connection after the first visit.

## Putting it on your phone

The files must be served from a web address (https) one time. After that it works offline.
Easiest: turn on GitHub Pages for this repo, then open
`https://missiondentalllc.github.io/App-development-/apps/CourtRotation/` on the phone,
then **Share → Add to Home Screen** (iPhone) or **⋮ → Install app** (Android).

## Files

| File | Purpose |
|---|---|
| `index.html` | The whole app (screens, timing, sub suggestions, saving) |
| `sw.js` | Offline cache. Change `VERSION` whenever a file changes so phones pick up the update. |
| `manifest.json`, `icon-*.png` | Home-screen install name and icon |
