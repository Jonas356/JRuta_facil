const DB_NAME = "rutafacil-offline";
const STORE = "sync";

function openDb() {
  return new Promise((resolve, reject) => {
    const request = indexedDB.open(DB_NAME, 1);
    request.onupgradeneeded = () => request.result.createObjectStore(STORE, { keyPath: "idempotency_key" });
    request.onerror = () => reject(request.error);
    request.onsuccess = () => resolve(request.result);
  });
}

async function queueSync(payload) {
  const db = await openDb();
  await new Promise((resolve, reject) => {
    const tx = db.transaction(STORE, "readwrite");
    tx.objectStore(STORE).put(payload);
    tx.oncomplete = resolve;
    tx.onerror = () => reject(tx.error);
  });
}

async function flushSync() {
  const db = await openDb();
  const items = await new Promise((resolve, reject) => {
    const tx = db.transaction(STORE, "readonly");
    const request = tx.objectStore(STORE).getAll();
    request.onsuccess = () => resolve(request.result);
    request.onerror = () => reject(request.error);
  });
  for (const item of items) {
    const response = await fetch("/api/chofer/sync", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(item),
    });
    if (response.ok) {
      await new Promise(resolve => {
        const tx = db.transaction(STORE, "readwrite");
        tx.objectStore(STORE).delete(item.idempotency_key);
        tx.oncomplete = resolve;
      });
    }
  }
}

window.addEventListener("online", flushSync);
document.getElementById("sync-button")?.addEventListener("click", flushSync);
if ("serviceWorker" in navigator) navigator.serviceWorker.register("/static/sw.js");
