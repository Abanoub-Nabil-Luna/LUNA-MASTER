const DB_NAME = "veio-luna-looks";
const DB_VERSION = 1;
const LOOKS_STORE = "looks";
const META_STORE = "meta";

export const LUNA_LOOK_SLOTS = Object.freeze(["daily", "formal"]);
export const MAX_LUNA_LOOK_BYTES = 20 * 1024 * 1024;

export function isLunaLookSlot(slot) {
  return LUNA_LOOK_SLOTS.includes(String(slot || ""));
}

export function validateLunaLookFile(file) {
  if (!file || !String(file.name || "").toLowerCase().endsWith(".glb")) {
    throw new TypeError("اختَر ملف شخصية GLB كاملًا.");
  }
  if (!Number.isFinite(file.size) || file.size < 32 || file.size > MAX_LUNA_LOOK_BYTES) {
    throw new RangeError("حجم المظهر يجب أن يكون أقل من 20 MB.");
  }
  return true;
}

function openDatabase() {
  return new Promise((resolve, reject) => {
    if (!globalThis.indexedDB) {
      reject(new Error("التخزين المحلي للمظاهر غير متاح في نسخة WebEngine الحالية."));
      return;
    }
    const request = globalThis.indexedDB.open(DB_NAME, DB_VERSION);
    request.onupgradeneeded = () => {
      const database = request.result;
      if (!database.objectStoreNames.contains(LOOKS_STORE)) {
        database.createObjectStore(LOOKS_STORE, { keyPath: "slot" });
      }
      if (!database.objectStoreNames.contains(META_STORE)) {
        database.createObjectStore(META_STORE, { keyPath: "key" });
      }
    };
    request.onsuccess = () => resolve(request.result);
    request.onerror = () => reject(request.error || new Error("تعذر فتح مخزن المظاهر المحلي."));
    request.onblocked = () => reject(new Error("مخزن المظاهر مشغول بنافذة أخرى من VEIO."));
  });
}

function transact(storeName, mode, action) {
  return openDatabase().then((database) => new Promise((resolve, reject) => {
    const transaction = database.transaction(storeName, mode);
    const store = transaction.objectStore(storeName);
    let request;
    try {
      request = action(store);
    } catch (error) {
      database.close();
      reject(error);
      return;
    }
    request.onsuccess = () => resolve(request.result);
    request.onerror = () => reject(request.error || new Error("تعذر تنفيذ عملية التخزين المحلي."));
    transaction.oncomplete = () => database.close();
    transaction.onerror = () => {
      database.close();
      reject(transaction.error || new Error("فشلت معاملة المظهر المحلي."));
    };
    transaction.onabort = () => {
      database.close();
      reject(transaction.error || new Error("تم إلغاء معاملة المظهر المحلي."));
    };
  }));
}

export async function saveLunaLook(slot, file) {
  if (!isLunaLookSlot(slot)) throw new TypeError("اختَر المظهر اليومي أو الرسمي.");
  validateLunaLookFile(file);
  const record = {
    slot,
    name: String(file.name || (slot + ".glb")).slice(0, 120),
    blob: file.slice(0, file.size, "model/gltf-binary"),
    size: file.size,
    updatedAt: Date.now()
  };
  await transact(LOOKS_STORE, "readwrite", (store) => store.put(record));
  await transact(META_STORE, "readwrite", (store) => store.put({ key: "activeSlot", value: slot }));
  return record;
}

export function getLunaLook(slot) {
  if (!isLunaLookSlot(slot)) return Promise.resolve(null);
  return transact(LOOKS_STORE, "readonly", (store) => store.get(slot));
}

export async function getActiveLunaLookSlot() {
  const record = await transact(META_STORE, "readonly", (store) => store.get("activeSlot"));
  return isLunaLookSlot(record?.value) ? record.value : "daily";
}

export async function setActiveLunaLookSlot(slot) {
  if (!isLunaLookSlot(slot)) throw new TypeError("مظهر LUNA غير معروف.");
  await transact(META_STORE, "readwrite", (store) => store.put({ key: "activeSlot", value: slot }));
  return slot;
}

export async function listLunaLooks() {
  return Promise.all(LUNA_LOOK_SLOTS.map(async (slot) => {
    const record = await getLunaLook(slot);
    return record ? { slot, name: record.name, size: record.size, updatedAt: record.updatedAt } : null;
  }));
}

export async function deleteLunaLook(slot) {
  if (!isLunaLookSlot(slot)) return false;
  await transact(LOOKS_STORE, "readwrite", (store) => store.delete(slot));
  const active = await getActiveLunaLookSlot();
  if (active === slot) await setActiveLunaLookSlot("daily");
  return true;
}
