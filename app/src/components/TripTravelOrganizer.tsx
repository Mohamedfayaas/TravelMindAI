import { useEffect, useState, type FormEvent } from "react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import {
  loadTripOrganizer,
  saveTripOrganizer,
  tripDocumentChecklist,
  type EmergencyContact,
  type TripOrganizerData,
} from "@/services/trip-organizer";

interface TripTravelOrganizerProps {
  tripId: string;
  userId: string;
}

const emptyData: TripOrganizerData = { contacts: [], checkedDocuments: {} };

export function TripTravelOrganizer({ tripId, userId }: TripTravelOrganizerProps) {
  const [data, setData] = useState<TripOrganizerData>(emptyData);
  const [contactName, setContactName] = useState("");
  const [contactRelationship, setContactRelationship] = useState("");
  const [contactPhone, setContactPhone] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(true);

  useEffect(() => {
    try {
      setData(loadTripOrganizer(userId, tripId));
      setError(null);
    } catch (loadError) {
      setError(loadError instanceof Error ? loadError.message : "Could not load the trip organizer.");
    } finally {
      setIsLoading(false);
    }
  }, [tripId, userId]);

  const updateData = (next: TripOrganizerData) => {
    try {
      saveTripOrganizer(userId, tripId, next);
      setData(next);
      setError(null);
    } catch (saveError) {
      setError(saveError instanceof Error ? saveError.message : "Could not save organizer changes.");
    }
  };

  const addContact = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    const name = contactName.trim();
    const phone = contactPhone.trim();
    if (!name || !phone) {
      setError("Enter an emergency contact name and phone number.");
      return;
    }
    const contact: EmergencyContact = {
      id: `${Date.now()}-${Math.random().toString(36).slice(2, 8)}`,
      name,
      relationship: contactRelationship.trim(),
      phone,
    };
    updateData({ ...data, contacts: [...data.contacts, contact] });
    setContactName("");
    setContactRelationship("");
    setContactPhone("");
  };

  const toggleDocument = (documentName: string) => {
    updateData({
      ...data,
      checkedDocuments: {
        ...data.checkedDocuments,
        [documentName]: !data.checkedDocuments[documentName],
      },
    });
  };

  const removeContact = (contactId: string) => {
    updateData({ ...data, contacts: data.contacts.filter((contact) => contact.id !== contactId) });
  };

  return (
    <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm" aria-labelledby="travel-organizer-heading">
      <div className="mb-4">
        <h2 id="travel-organizer-heading" className="text-xl font-bold text-slate-950">Trip documents & emergency contacts</h2>
        <p className="mt-1 text-sm text-slate-600">
          Checklist and contacts are stored only in this browser on this device. Do not enter document numbers or upload document copies here.
        </p>
      </div>
      {error && <p role="alert" className="mb-4 rounded-lg bg-rose-50 p-3 text-sm text-rose-800">{error}</p>}
      {isLoading ? (
        <p className="text-sm text-slate-500">Loading your local organizer…</p>
      ) : (
        <div className="grid gap-6 lg:grid-cols-2">
          <div>
            <h3 className="font-semibold text-slate-900">Travel document checklist</h3>
            <div className="mt-3 space-y-3">
              {tripDocumentChecklist.map((documentName) => (
                <label key={documentName} className="flex items-center gap-3 text-sm text-slate-700">
                  <input
                    type="checkbox"
                    checked={Boolean(data.checkedDocuments[documentName])}
                    onChange={() => toggleDocument(documentName)}
                    className="h-4 w-4 rounded border-slate-300 text-teal-700"
                  />
                  {documentName}
                </label>
              ))}
            </div>
          </div>
          <div>
            <h3 className="font-semibold text-slate-900">Emergency contacts</h3>
            <form onSubmit={addContact} className="mt-3 grid gap-2 sm:grid-cols-2">
              <Input aria-label="Contact name" value={contactName} onChange={(event) => setContactName(event.target.value)} placeholder="Name" maxLength={100} />
              <Input aria-label="Relationship" value={contactRelationship} onChange={(event) => setContactRelationship(event.target.value)} placeholder="Relationship (optional)" maxLength={80} />
              <Input aria-label="Contact phone" value={contactPhone} onChange={(event) => setContactPhone(event.target.value)} placeholder="Phone number" type="tel" maxLength={40} />
              <Button type="submit">Add contact</Button>
            </form>
            <ul className="mt-4 space-y-2">
              {data.contacts.map((contact) => (
                <li key={contact.id} className="flex items-center justify-between gap-3 rounded-xl bg-slate-50 p-3">
                  <div className="min-w-0">
                    <p className="truncate text-sm font-semibold text-slate-900">{contact.name}</p>
                    <p className="text-sm text-slate-600">
                      {contact.phone}{contact.relationship ? ` · ${contact.relationship}` : ""}
                    </p>
                  </div>
                  <Button type="button" variant="outline" size="sm" onClick={() => removeContact(contact.id)} aria-label={`Remove ${contact.name}`}>
                    Remove
                  </Button>
                </li>
              ))}
              {data.contacts.length === 0 && <li className="text-sm text-slate-500">No contacts saved for this trip.</li>}
            </ul>
          </div>
        </div>
      )}
    </section>
  );
}
