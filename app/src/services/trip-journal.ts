export interface TripJournalPhoto {
  id: string;
  fileName: string;
  blob: Blob;
}

export interface TripJournalEntry {
  userId: string;
  tripId: string;
  dayNumber: number;
  notes: string;
  photos: TripJournalPhoto[];
  updatedAt: string;
}

interface StoredTripJournalEntry extends TripJournalEntry {
  key: string;
}

const DATABASE_NAME = 'travelmind-trip-journal';
const DATABASE_VERSION = 1;
const STORE_NAME = 'entries';

let databasePromise: Promise<IDBDatabase> | null = null;

function entryKey(userId: string, tripId: string, dayNumber: number) {
  return `${encodeURIComponent(userId)}:${encodeURIComponent(tripId)}:${dayNumber}`;
}

function openDatabase(): Promise<IDBDatabase> {
  if (typeof indexedDB === 'undefined') {
    return Promise.reject(new Error('This browser does not support offline trip journals.'));
  }
  if (databasePromise) return databasePromise;

  databasePromise = new Promise((resolve, reject) => {
    const request = indexedDB.open(DATABASE_NAME, DATABASE_VERSION);
    request.onupgradeneeded = () => {
      const store = request.result.createObjectStore(STORE_NAME, { keyPath: 'key' });
      store.createIndex('userId', 'userId', { unique: false });
    };
    request.onsuccess = () => {
      const database = request.result;
      database.onversionchange = () => database.close();
      resolve(database);
    };
    request.onerror = () => {
      databasePromise = null;
      reject(request.error ?? new Error('Could not open offline trip journal storage.'));
    };
  });

  return databasePromise;
}

function waitForTransaction(transaction: IDBTransaction): Promise<void> {
  return new Promise((resolve, reject) => {
    transaction.oncomplete = () => resolve();
    transaction.onabort = () => reject(
      transaction.error ?? new Error('Trip journal storage transaction was aborted.'),
    );
    transaction.onerror = () => reject(
      transaction.error ?? new Error('Could not update trip journal storage.'),
    );
  });
}

export async function getTripJournalEntry(
  userId: string,
  tripId: string,
  dayNumber: number,
): Promise<TripJournalEntry | null> {
  const database = await openDatabase();
  const transaction = database.transaction(STORE_NAME, 'readonly');
  const request = transaction.objectStore(STORE_NAME).get(entryKey(userId, tripId, dayNumber));
  const storedEntry = await new Promise<StoredTripJournalEntry | undefined>((resolve, reject) => {
    request.onsuccess = () => resolve(request.result as StoredTripJournalEntry | undefined);
    request.onerror = () => reject(request.error ?? new Error('Could not load this journal entry.'));
  });
  await waitForTransaction(transaction);

  if (!storedEntry) return null;
  return {
    userId: storedEntry.userId,
    tripId: storedEntry.tripId,
    dayNumber: storedEntry.dayNumber,
    notes: storedEntry.notes,
    photos: storedEntry.photos,
    updatedAt: storedEntry.updatedAt,
  };
}

export async function saveTripJournalEntry(entry: TripJournalEntry): Promise<void> {
  const database = await openDatabase();
  const transaction = database.transaction(STORE_NAME, 'readwrite');
  const done = waitForTransaction(transaction);
  const storedEntry: StoredTripJournalEntry = {
    ...entry,
    key: entryKey(entry.userId, entry.tripId, entry.dayNumber),
  };
  transaction.objectStore(STORE_NAME).put(storedEntry);
  await done;
}

export async function clearTripJournalEntries(userId?: string): Promise<void> {
  if (typeof indexedDB === 'undefined') return;

  const database = await openDatabase();
  const transaction = database.transaction(STORE_NAME, 'readwrite');
  const store = transaction.objectStore(STORE_NAME);
  if (!userId) {
    store.clear();
  } else {
    const request = store.index('userId').openCursor(IDBKeyRange.only(userId));
    request.onsuccess = () => {
      const cursor = request.result;
      if (cursor) {
        cursor.delete();
        cursor.continue();
      }
    };
  }
  await waitForTransaction(transaction);
}
