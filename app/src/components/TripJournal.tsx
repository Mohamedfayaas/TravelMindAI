import { useEffect, useState, type ChangeEvent } from 'react';
import { ImagePlus, Loader2, NotebookPen, Save, Trash2 } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Input } from '@/components/ui/input';
import { Textarea } from '@/components/ui/textarea';
import { formatDateTime } from '@/services/date-format';
import {
  getTripJournalEntry,
  saveTripJournalEntry,
  type TripJournalEntry,
  type TripJournalPhoto,
} from '@/services/trip-journal';
import type { DayItinerary } from '@/types';

const MAX_PHOTOS_PER_DAY = 8;
const MAX_PHOTO_SIZE_BYTES = 5 * 1024 * 1024;
const emptyDays = [{ day_number: 1, title: 'Day 1' }];

interface TripJournalProps {
  tripId: string | number;
  userId: string;
  days: DayItinerary[];
}

function getErrorMessage(error: unknown) {
  return error instanceof Error ? error.message : String(error);
}

function createPhotoId() {
  return typeof crypto !== 'undefined' && typeof crypto.randomUUID === 'function'
    ? crypto.randomUUID()
    : `${Date.now()}-${Math.random().toString(36).slice(2)}`;
}

export function TripJournal({ tripId, userId, days }: TripJournalProps) {
  const dayOptions = days.length > 0
    ? days.map(({ day_number, title }) => ({ day_number, title }))
    : emptyDays;
  const firstDayNumber = dayOptions[0].day_number;
  const [activeDayNumber, setActiveDayNumber] = useState(firstDayNumber);
  const [entry, setEntry] = useState<TripJournalEntry | null>(null);
  const [notesDraft, setNotesDraft] = useState('');
  const [photoUrls, setPhotoUrls] = useState<Record<string, string>>({});
  const [isLoading, setIsLoading] = useState(true);
  const [isSaving, setIsSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    setActiveDayNumber(firstDayNumber);
  }, [tripId, firstDayNumber]);

  useEffect(() => {
    let active = true;
    setIsLoading(true);
    setEntry(null);
    setNotesDraft('');
    setError(null);

    void getTripJournalEntry(userId, String(tripId), activeDayNumber)
      .then((savedEntry) => {
        if (!active) return;
        const nextEntry = savedEntry ?? {
          userId,
          tripId: String(tripId),
          dayNumber: activeDayNumber,
          notes: '',
          photos: [],
          updatedAt: '',
        };
        setEntry(nextEntry);
        setNotesDraft(nextEntry.notes);
      })
      .catch((loadError: unknown) => {
        if (active) setError(`Could not load this journal entry: ${getErrorMessage(loadError)}`);
      })
      .finally(() => {
        if (active) setIsLoading(false);
      });

    return () => {
      active = false;
    };
  }, [userId, tripId, activeDayNumber]);

  useEffect(() => {
    const urls = new Map<string, string>();
    for (const photo of entry?.photos ?? []) {
      urls.set(photo.id, URL.createObjectURL(photo.blob));
    }
    setPhotoUrls(Object.fromEntries(urls));
    return () => {
      urls.forEach((url) => URL.revokeObjectURL(url));
    };
  }, [entry?.photos]);

  const persistEntry = async (nextEntry: TripJournalEntry): Promise<boolean> => {
    setIsSaving(true);
    setError(null);
    try {
      await saveTripJournalEntry(nextEntry);
      setEntry(nextEntry);
      setNotesDraft(nextEntry.notes);
      return true;
    } catch (saveError) {
      setError(`Could not save this journal entry: ${getErrorMessage(saveError)}`);
      return false;
    } finally {
      setIsSaving(false);
    }
  };

  const handleDayChange = async (event: ChangeEvent<HTMLSelectElement>) => {
    const nextDayNumber = Number(event.target.value);
    if (entry && notesDraft !== entry.notes) {
      const saved = await persistEntry({
        ...entry,
        notes: notesDraft,
        updatedAt: new Date().toISOString(),
      });
      if (!saved) return;
    }
    setActiveDayNumber(nextDayNumber);
  };

  const handleSaveNotes = async () => {
    if (!entry || notesDraft === entry.notes) return;
    await persistEntry({
      ...entry,
      notes: notesDraft,
      updatedAt: new Date().toISOString(),
    });
  };

  const handlePhotoSelection = async (event: ChangeEvent<HTMLInputElement>) => {
    const selectedFiles = Array.from(event.target.files ?? []);
    event.target.value = '';
    if (!entry || selectedFiles.length === 0) return;

    if (entry.photos.length + selectedFiles.length > MAX_PHOTOS_PER_DAY) {
      setError(`You can save up to ${MAX_PHOTOS_PER_DAY} photos per day.`);
      return;
    }
    if (selectedFiles.some((file) => !file.type.startsWith('image/'))) {
      setError('Choose image files only.');
      return;
    }
    if (selectedFiles.some((file) => file.size > MAX_PHOTO_SIZE_BYTES)) {
      setError('Each photo must be 5 MB or smaller.');
      return;
    }

    const newPhotos: TripJournalPhoto[] = selectedFiles.map((file) => ({
      id: createPhotoId(),
      fileName: file.name,
      blob: file,
    }));
    await persistEntry({
      ...entry,
      notes: notesDraft,
      photos: [...entry.photos, ...newPhotos],
      updatedAt: new Date().toISOString(),
    });
  };

  const handleRemovePhoto = async (photoId: string) => {
    if (!entry) return;
    await persistEntry({
      ...entry,
      notes: notesDraft,
      photos: entry.photos.filter((photo) => photo.id !== photoId),
      updatedAt: new Date().toISOString(),
    });
  };

  const notesChanged = entry !== null && notesDraft !== entry.notes;

  return (
    <Card className="rounded-2xl border-slate-200 shadow-sm">
      <CardHeader>
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <CardTitle className="flex items-center gap-2 text-lg">
              <NotebookPen className="h-5 w-5 text-teal-600" />
              Trip Journal
            </CardTitle>
            <p className="mt-1 text-sm text-slate-600">
              Keep notes and photos for each day, saved privately on this browser.
            </p>
          </div>
          <label className="flex items-center gap-2 text-sm font-medium text-slate-700">
            Itinerary day
            <select
              aria-label="Journal itinerary day"
              className="h-10 rounded-lg border border-slate-300 bg-white px-3"
              value={activeDayNumber}
              onChange={(event) => void handleDayChange(event)}
              disabled={isLoading || isSaving}
            >
              {dayOptions.map((day) => (
                <option key={day.day_number} value={day.day_number}>
                  Day {day.day_number}: {day.title}
                </option>
              ))}
            </select>
          </label>
        </div>
      </CardHeader>

      <CardContent className="space-y-4">
        {error && (
          <p role="alert" className="rounded-lg bg-red-50 p-3 text-sm text-red-700">
            {error}
          </p>
        )}

        {isLoading ? (
          <div className="flex items-center gap-2 py-4 text-sm text-slate-500">
            <Loader2 className="h-4 w-4 animate-spin" />
            Loading this day&apos;s journal…
          </div>
        ) : entry ? (
          <>
            <label className="block space-y-2">
              <span className="text-sm font-medium text-slate-800">Day notes</span>
              <Textarea
                aria-label="Day journal notes"
                value={notesDraft}
                onChange={(event) => setNotesDraft(event.target.value)}
                maxLength={5000}
                rows={5}
                placeholder="What did you enjoy? Add places to revisit, helpful tips, or memories…"
                disabled={isSaving}
              />
            </label>
            <div className="flex flex-wrap items-center justify-between gap-3">
              <p className="text-xs text-slate-500" role="status">
                {isSaving
                  ? 'Saving on this browser…'
                  : notesChanged
                    ? 'You have unsaved notes.'
                    : entry.updatedAt
                      ? `Saved ${formatDateTime(entry.updatedAt)}`
                      : 'No notes or photos saved for this day yet.'}
              </p>
              <div className="flex gap-2">
                <Button
                  type="button"
                  variant="outline"
                  onClick={() => void handleSaveNotes()}
                  disabled={!notesChanged || isSaving}
                >
                  {isSaving ? <Loader2 className="mr-2 h-4 w-4 animate-spin" /> : <Save className="mr-2 h-4 w-4" />}
                  Save notes
                </Button>
                <label className="inline-flex cursor-pointer items-center rounded-md border border-slate-200 bg-white px-3 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50">
                  <ImagePlus className="mr-2 h-4 w-4" />
                  Add photos
                  <Input
                    type="file"
                    accept="image/*"
                    multiple
                    aria-label="Add journal photos"
                    className="sr-only"
                    onChange={(event) => void handlePhotoSelection(event)}
                    disabled={isSaving || entry.photos.length >= MAX_PHOTOS_PER_DAY}
                  />
                </label>
              </div>
            </div>
            <p className="text-xs text-slate-500">
              Up to {MAX_PHOTOS_PER_DAY} photos per day, 5 MB each. Journal entries are stored on this device and cleared when you log out.
            </p>

            {entry.photos.length > 0 ? (
              <div className="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-4">
                {entry.photos.map((photo) => (
                  <figure key={photo.id} className="group relative overflow-hidden rounded-xl border border-slate-200">
                    {photoUrls[photo.id] ? (
                      <img
                        src={photoUrls[photo.id]}
                        alt={photo.fileName}
                        className="h-36 w-full object-cover"
                      />
                    ) : (
                      <div className="flex h-36 items-center justify-center bg-slate-100 text-sm text-slate-500">
                        Photo preview unavailable
                      </div>
                    )}
                    <figcaption className="truncate px-2 py-1 text-xs text-slate-600">
                      {photo.fileName}
                    </figcaption>
                    <Button
                      type="button"
                      size="icon"
                      variant="destructive"
                      aria-label={`Remove ${photo.fileName}`}
                      className="absolute right-2 top-2 h-8 w-8 opacity-100 sm:opacity-0 sm:group-hover:opacity-100"
                      onClick={() => void handleRemovePhoto(photo.id)}
                      disabled={isSaving}
                    >
                      <Trash2 className="h-4 w-4" />
                    </Button>
                  </figure>
                ))}
              </div>
            ) : (
              <p className="rounded-xl border border-dashed border-slate-300 py-6 text-center text-sm text-slate-500">
                No photos added to this day yet.
              </p>
            )}
          </>
        ) : null}
      </CardContent>
    </Card>
  );
}
