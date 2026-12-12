// Shared storage for Court Rotation (Firebase Firestore).
// Every phone keeps its own saved copy, so the app works with no signal; changes made
// offline are queued and sent when the phone is back online. Everyone using the same
// team code reads and changes the same document: courts/<team>.
const V = "13.5.0";
const { initializeApp } = await import(`https://www.gstatic.com/firebasejs/${V}/firebase-app.js`);
const {
  initializeFirestore, persistentLocalCache, persistentMultipleTabManager,
  doc, setDoc, onSnapshot, serverTimestamp, connectFirestoreEmulator,
} = await import(`https://www.gstatic.com/firebasejs/${V}/firebase-firestore.js`);

let db = null;

// hooks: { deviceId, get(): state, apply(state), status(kind, err) }
export function start(config, team, hooks) {
  if (!db) {
    const app = initializeApp(config);
    db = initializeFirestore(app, {
      localCache: persistentLocalCache({ tabManager: persistentMultipleTabManager() }),
    });
    if (config.emulator) connectFirestoreEmulator(db, config.emulator.host, config.emulator.port); // testing only

  }
  const ref = doc(db, "courts", team);
  let ready = false;      // don't send anything until we know what's already stored
  let pending = null, timer = null;

  function send(state) {
    setDoc(ref, {
      state: JSON.stringify(state), rev: state.rev || 0, by: hooks.deviceId, updatedAt: serverTimestamp(),
    }).catch((e) => hooks.status("error", e));
  }
  function push(state) {
    pending = state;
    if (!ready) return;
    clearTimeout(timer);
    timer = setTimeout(() => { send(pending); pending = null; }, 250);
  }

  const unsub = onSnapshot(ref, { includeMetadataChanges: true }, (snap) => {
    const m = snap.metadata;
    hooks.status(m.hasPendingWrites ? "saving" : m.fromCache ? "offline" : "synced");
    if (m.hasPendingWrites) return; // our own change on its way up
    if (!snap.exists()) {
      // Nothing stored for this team yet (checked with the server): this phone starts it.
      if (!m.fromCache && !ready) { ready = true; send(hooks.get()); }
      return;
    }
    const d = snap.data();
    const firstLoad = !ready;
    ready = true;
    if (!firstLoad && d.by === hooks.deviceId && d.rev === hooks.get().rev) return; // echo of our own save
    try { hooks.apply(JSON.parse(d.state)); } catch (e) { hooks.status("error", e); }
    if (pending && !firstLoad) push(pending);
  }, (e) => hooks.status("error", e));

  return { push, stop() { clearTimeout(timer); unsub(); } };
}
