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

## Saving, offline and sharing

- **Remembers everything.** Every tap is saved on the phone. Leave the app, reload, close it or restart the phone: it comes back exactly as it was. The game clock keeps running while it's closed.
- **Works offline.** After the first visit, the app opens with no Wi-Fi or signal (`sw.js` keeps a copy).
- **Shared by text message.** Settings → *Share with others* → **Start sharing** makes a private team link. **Text the link** opens your Messages app with it filled in. Whoever taps it sees *"Join and save on this phone"*: one tap and they have the same players, times and subs, with no account or app store. Anyone in the group can make changes, and everyone sees them within a second or two.
- **Each phone keeps its own copy.** Changes made with no signal are saved on that phone and sent automatically when it's back online. If two people change things at the same moment, the last change wins.
- **Lost the link?** Settings → *I have a code* and type the team code.
- Sharing needs the one-time Firebase setup below. Until then the app works on one phone only.

## Turn on sharing (one time, about 10 minutes, free)

Sharing uses Google Firebase (free "Spark" plan) as the shared database.

1. Go to https://console.firebase.google.com and sign in with a Google account.
2. **Create a project** (e.g. `court-rotation`). Google Analytics is not needed.
3. Left menu → **Build → Firestore Database → Create database** → pick a US location → **Start in production mode**.
4. Firestore → **Rules** tab → paste in the contents of `firestore.rules` → **Publish**.
5. Project settings (gear icon) → **Your apps** → **Web (`</>`)** → name it → **Register app**. Copy the `firebaseConfig` values.
6. Paste them into `config.js` in place of `null` (there's an example in the file). Change `VERSION` in `sw.js` so phones pick up the change.
7. Publish the folder (GitHub Pages, below) and open it on your phone.

## Putting it on your phone

The files must be served from a web address (https) one time. After that it works offline.
With GitHub Pages turned on for this repo, open
`https://missiondentalllc.github.io/App-development-/apps/CourtRotation/` on the phone,
then **Share → Add to Home Screen** (iPhone) or **⋮ → Install app** (Android).

On iPhone the home-screen app keeps its own storage, separate from Safari. Open the team link in Safari, tap Join, then Add to Home Screen: the team code is built into the home-screen app, so it joins the same team on first open.

## Files

| File | Purpose |
|---|---|
| `index.html` | The whole app (screens, timing, sub suggestions, saving) |
| `sync.js` | Sharing: keeps each phone's copy in step with the shared database (Firebase Firestore), including changes made offline |
| `config.js` | Your Firebase settings (empty = sharing off) |
| `firestore.rules`, `firebase.json` | Database security rules: only `courts/<team code>` can be read or written |
| `sw.js` | Offline cache. Change `VERSION` whenever a file changes so phones pick up the update. |
| `manifest.json`, `icon-*.png` | Home-screen install name and icon |
