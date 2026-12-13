import { useState, type FormEvent } from 'react';
import { Building2, Pencil, Plus, Star, Trash2 } from 'lucide-react';
import { api } from '../api/endpoints';
import { errorMessage } from '../api/client';
import { LISTING_TYPES, PROPERTY_STATUSES, PROPERTY_TYPES } from '../api/contract';
import type { Property, PropertyInput } from '../api/types';
import { changed } from '../lib/derive';
import { useAsync, useDebounced } from '../lib/useAsync';
import { AsyncBoundary, Field, Modal, PageHeader, Pagination, StatusBadge } from '../components/ui';
import { useToast } from '../components/Toast';
import { money, orDash, titleCase } from '../lib/format';

const PAGE_SIZE = 12;
const STATUS_OPTIONS: string[] = [...PROPERTY_STATUSES];

function Thumb({ src, alt }: { src?: string; alt: string }) {
  const [broken, setBroken] = useState(false);
  if (!src || broken) {
    return (
      <div className="flex h-full w-full items-center justify-center bg-slate text-muted" aria-hidden>
        <Building2 className="h-6 w-6" />
      </div>
    );
  }
  return <img src={src} alt={alt} loading="lazy" onError={() => setBroken(true)} className="h-full w-full object-cover" />;
}

interface Form {
  title: string;
  description: string;
  price: string;
  propertyType: string;
  bedrooms: string;
  bathrooms: string;
  areaSqft: string;
  city: string;
  locality: string;
  address: string;
  amenities: string;
  imageUrls: string;
  status: string;
  listingType: string;
  isFeatured: boolean;
}
type TextKey = Exclude<keyof Form, 'isFeatured'>;

const empty: Form = { title: '', description: '', price: '', propertyType: 'condo', bedrooms: '', bathrooms: '', areaSqft: '', city: '', locality: '', address: '', amenities: '', imageUrls: '', status: 'available', listingType: 'sale', isFeatured: false };
const fromProperty = (p: Property): Form => ({
  title: p.title,
  description: p.description ?? '',
  price: p.price?.toString() ?? '',
  propertyType: p.propertyType ?? '',
  bedrooms: p.bedrooms?.toString() ?? '',
  bathrooms: p.bathrooms?.toString() ?? '',
  areaSqft: p.areaSqft?.toString() ?? '',
  city: p.city ?? '',
  locality: p.locality ?? '',
  address: p.address ?? '',
  amenities: p.amenities.join(', '),
  imageUrls: p.imageUrls.join('\n'),
  status: p.status,
  listingType: p.listingType ?? 'sale',
  isFeatured: p.isFeatured,
});
const toInput = (f: Form): PropertyInput => ({
  title: f.title.trim(),
  description: f.description.trim(),
  price: n(f.price),
  propertyType: f.propertyType,
  listingType: f.listingType,
  bedrooms: n(f.bedrooms),
  bathrooms: n(f.bathrooms),
  areaSqft: n(f.areaSqft),
  city: f.city.trim(),
  locality: f.locality.trim(),
  address: f.address.trim(),
  amenities: f.amenities.split(/[,\n]/).map((s) => s.trim()).filter(Boolean),
  imageUrls: f.imageUrls.split('\n').map((s) => s.trim()).filter(Boolean),
  status: f.status,
  isFeatured: f.isFeatured,
});
const n = (s: string) => (s.trim() === '' ? null : Number(s));

export function validateProperty(f: Form): Partial<Record<keyof Form, string>> {
  const e: Partial<Record<keyof Form, string>> = {};
  if (!f.title.trim()) e.title = 'Title is required.';
  if (f.price.trim() === '' || !(Number(f.price) >= 0)) e.price = 'Enter a price of 0 or more.';
  // bedrooms, bathrooms and area_sqft are non-nullable columns in the contract.
  for (const k of ['bedrooms', 'bathrooms', 'areaSqft'] as const) {
    if (f[k].trim() === '' || !(Number(f[k]) >= 0)) e[k] = 'Enter a number of 0 or more.';
  }
  for (const k of ['bedrooms', 'areaSqft'] as const) {
    if (!e[k] && !Number.isInteger(Number(f[k]))) e[k] = 'Whole number required.';
  }
  for (const k of ['city', 'locality', 'address'] as const) {
    if (!f[k].trim()) e[k] = 'Required.';
  }
  const bad = f.imageUrls
    .split('\n')
    .map((s) => s.trim())
    .filter(Boolean)
    .find((u) => !/^(https?:\/\/|\/)/i.test(u));
  if (bad) e.imageUrls = 'Image URLs must start with http(s):// or /';
  return e;
}

function PropertyForm({ initial, onCancel, onSaved }: { initial: Property | null; onCancel: () => void; onSaved: () => void }) {
  const toast = useToast();
  const [f, setF] = useState<Form>(initial ? fromProperty(initial) : empty);
  const [errors, setErrors] = useState<Partial<Record<keyof Form, string>>>({});
  const [saving, setSaving] = useState(false);
  const statuses = STATUS_OPTIONS.includes(f.status) ? STATUS_OPTIONS : [...STATUS_OPTIONS, f.status];
  const types: string[] = (PROPERTY_TYPES as readonly string[]).includes(f.propertyType) || !f.propertyType ? [...PROPERTY_TYPES] : [...PROPERTY_TYPES, f.propertyType];

  const bind = (k: TextKey) => ({
    id: `pf-${k}`,
    className: 'input',
    value: f[k],
    'aria-invalid': !!errors[k],
    'aria-describedby': errors[k] ? `pf-${k}-err` : undefined,
    onChange: (e: { target: { value: string } }) => setF({ ...f, [k]: e.target.value }),
  });

  const submit = async (e: FormEvent) => {
    e.preventDefault();
    const errs = validateProperty(f);
    setErrors(errs);
    if (Object.keys(errs).length) return;
    const body = toInput(f);
    // PATCH sends only the fields that changed (PropertyUpdate is partial).
    const patch = initial ? changed(toInput(fromProperty(initial)), body) : body;
    if (initial && Object.keys(patch).length === 0) {
      onCancel();
      return;
    }
    setSaving(true);
    try {
      if (initial) await api.updateProperty(initial.id, patch);
      else await api.createProperty(body);
      toast('success', initial ? 'Property updated.' : 'Property created.');
      onSaved();
    } catch (err) {
      toast('error', `Could not save property: ${errorMessage(err)}`);
    } finally {
      setSaving(false);
    }
  };

  return (
    <form onSubmit={submit} noValidate>
      <p className="mb-4 rounded-lg border border-gold/30 bg-gold/10 p-3 text-xs text-gold">Demo inventory only. Use fictional demo addresses — do not enter real listings.</p>
      <div className="grid gap-4 sm:grid-cols-2">
        <div className="sm:col-span-2"><Field label="Title *" htmlFor="pf-title" error={errors.title}><input {...bind('title')} /></Field></div>
        <Field label="Price (USD) *" htmlFor="pf-price" error={errors.price}><input {...bind('price')} inputMode="numeric" /></Field>
        <Field label="Status" htmlFor="pf-status">
          <select {...bind('status')}>{statuses.map((s) => <option key={s} value={s}>{titleCase(s)}</option>)}</select>
        </Field>
        <Field label="Type *" htmlFor="pf-propertyType">
          <select {...bind('propertyType')}>{types.map((s) => <option key={s} value={s}>{titleCase(s)}</option>)}</select>
        </Field>
        <Field label="Listing type" htmlFor="pf-listingType">
          <select {...bind('listingType')}>{LISTING_TYPES.map((s) => <option key={s} value={s}>{s === 'sale' ? 'For sale' : 'For rent'}</option>)}</select>
        </Field>
        <Field label="City *" htmlFor="pf-city" error={errors.city}><input {...bind('city')} /></Field>
        <Field label="Locality *" htmlFor="pf-locality" error={errors.locality}><input {...bind('locality')} /></Field>
        <Field label="Bedrooms *" htmlFor="pf-bedrooms" error={errors.bedrooms}><input {...bind('bedrooms')} inputMode="numeric" /></Field>
        <Field label="Bathrooms *" htmlFor="pf-bathrooms" error={errors.bathrooms}><input {...bind('bathrooms')} inputMode="decimal" /></Field>
        <Field label="Area (sqft) *" htmlFor="pf-areaSqft" error={errors.areaSqft}><input {...bind('areaSqft')} inputMode="numeric" /></Field>
        <Field label="Demo address *" htmlFor="pf-address" error={errors.address}><input {...bind('address')} /></Field>
        <div className="sm:col-span-2"><Field label="Description" htmlFor="pf-description"><textarea {...bind('description')} rows={3} /></Field></div>
        <div className="sm:col-span-2"><Field label="Amenities (comma separated)" htmlFor="pf-amenities"><input {...bind('amenities')} /></Field></div>
        <div className="sm:col-span-2"><Field label="Image URLs (one per line)" htmlFor="pf-imageUrls" error={errors.imageUrls}><textarea {...bind('imageUrls')} rows={2} /></Field></div>
        <label className="flex items-center gap-2 text-sm sm:col-span-2">
          <input type="checkbox" className="h-4 w-4 accent-[#438BFF]" checked={f.isFeatured} onChange={(e) => setF({ ...f, isFeatured: e.target.checked })} />
          Featured listing
        </label>
      </div>
      <div className="mt-6 flex justify-end gap-2">
        <button type="button" className="btn-ghost" onClick={onCancel}>Cancel</button>
        <button type="submit" className="btn-primary" disabled={saving}>{saving ? 'Saving…' : initial ? 'Save changes' : 'Create property'}</button>
      </div>
    </form>
  );
}

export default function Properties() {
  const toast = useToast();
  const [page, setPage] = useState(1);
  const [searchText, setSearchText] = useState('');
  const [status, setStatus] = useState('');
  const [listingType, setListingType] = useState('');
  const search = useDebounced(searchText);
  const [editing, setEditing] = useState<Property | 'new' | null>(null);
  const [deleting, setDeleting] = useState<Property | null>(null);
  const [busy, setBusy] = useState(false);

  const { data, loading, error, reload } = useAsync(
    () => api.properties({ page, pageSize: PAGE_SIZE, search, status, listing_type: listingType, sort: 'created_at', order: 'desc' }),
    [page, search, status, listingType],
  );

  const confirmDelete = async () => {
    if (!deleting) return;
    setBusy(true);
    try {
      await api.deleteProperty(deleting.id);
      toast('success', `Deleted “${deleting.title}”.`);
      setDeleting(null);
      // Deleting the last row of a page would otherwise leave an empty page.
      if (data && data.items.length === 1 && page > 1) setPage(page - 1);
      else reload();
    } catch (err) {
      toast('error', `Could not delete property: ${errorMessage(err)}`);
    } finally {
      setBusy(false);
    }
  };

  return (
    <>
      <PageHeader
        title="Properties"
        subtitle="Fictional demo inventory — not verified live listings."
        actions={<button className="btn-primary" onClick={() => setEditing('new')}><Plus className="h-4 w-4" /> Add property</button>}
      />

      <div className="card mb-4 grid gap-3 p-4 sm:grid-cols-4">
        <div className="sm:col-span-2">
          <label htmlFor="p-search" className="sr-only">Search properties</label>
          <input id="p-search" className="input" placeholder="Search properties…" value={searchText} onChange={(e) => { setSearchText(e.target.value); setPage(1); }} />
        </div>
        <div>
          <label htmlFor="p-status" className="sr-only">Status</label>
          <select id="p-status" className="input" value={status} onChange={(e) => { setStatus(e.target.value); setPage(1); }}>
            <option value="">All statuses</option>
            {STATUS_OPTIONS.map((s) => <option key={s} value={s}>{titleCase(s)}</option>)}
          </select>
        </div>
        <div>
          <label htmlFor="p-listing" className="sr-only">Listing type</label>
          <select id="p-listing" className="input" value={listingType} onChange={(e) => { setListingType(e.target.value); setPage(1); }}>
            <option value="">Sale and rent</option>
            <option value="sale">For sale</option>
            <option value="rent">For rent</option>
          </select>
        </div>
      </div>

      <div className="card overflow-hidden">
        <AsyncBoundary loading={loading} error={error} onRetry={reload} empty={!data || data.items.length === 0} emptyTitle={search || status || listingType ? 'No properties match' : 'No properties yet'} emptyHint={search || status || listingType ? 'Adjust or clear the filters.' : 'Add a demo property to get started.'}>
          <div className="overflow-x-auto">
            <table className="w-full min-w-[860px]">
              <thead className="border-b border-slate-600/60">
                <tr>
                  <th className="th">Property</th><th className="th">Price</th><th className="th">Type</th>
                  <th className="th">Bd / Ba</th><th className="th">Sqft</th><th className="th">Status</th><th className="th"><span className="sr-only">Actions</span></th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-600/50">
                {data?.items.map((p) => (
                  <tr key={p.id} className="hover:bg-slate/40">
                    <td className="td">
                      <div className="flex items-center gap-3">
                        <div className="h-12 w-16 shrink-0 overflow-hidden rounded-md"><Thumb src={p.imageUrls[0]} alt="" /></div>
                        <div className="min-w-0">
                          <p className="flex items-center gap-1.5 font-semibold">
                            <span className="truncate">{p.title}</span>
                            {p.isFeatured && <Star className="h-3.5 w-3.5 shrink-0 fill-gold text-gold" aria-label="Featured" />}
                          </p>
                          <p className="truncate text-xs text-muted">{[p.locality, p.city].filter(Boolean).join(', ') || '—'}</p>
                        </div>
                      </div>
                    </td>
                    <td className="td whitespace-nowrap font-semibold tabular-nums">{money(p.price)}{p.listingType === 'rent' && <span className="font-normal text-muted"> · rent</span>}</td>
                    <td className="td whitespace-nowrap">{p.propertyType ? titleCase(p.propertyType) : '—'}</td>
                    <td className="td tabular-nums">{orDash(p.bedrooms)} / {orDash(p.bathrooms)}</td>
                    <td className="td tabular-nums">{p.areaSqft?.toLocaleString() ?? '—'}</td>
                    <td className="td"><StatusBadge status={p.status} /></td>
                    <td className="td">
                      <div className="flex justify-end gap-1">
                        <button className="btn-ghost px-2" aria-label={`Edit ${p.title}`} onClick={() => setEditing(p)}><Pencil className="h-4 w-4" /></button>
                        <button className="btn-danger px-2" aria-label={`Delete ${p.title}`} onClick={() => setDeleting(p)}><Trash2 className="h-4 w-4" /></button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          {data && <Pagination page={data.page} pageSize={data.pageSize} total={data.total} totalPages={data.totalPages} onPage={setPage} />}
        </AsyncBoundary>
      </div>

      {editing && (
        <Modal title={editing === 'new' ? 'Add property' : 'Edit property'} onClose={() => setEditing(null)}>
          <PropertyForm initial={editing === 'new' ? null : editing} onCancel={() => setEditing(null)} onSaved={() => { setEditing(null); reload(); }} />
        </Modal>
      )}

      {deleting && (
        <Modal title="Delete property?" onClose={() => setDeleting(null)}>
          <p className="text-sm">This permanently removes <strong>{deleting.title}</strong>. The backend decides what happens to appointments that reference it.</p>
          <div className="mt-6 flex justify-end gap-2">
            <button className="btn-ghost" onClick={() => setDeleting(null)}>Cancel</button>
            <button className="btn-danger" onClick={confirmDelete} disabled={busy}>{busy ? 'Deleting…' : 'Delete'}</button>
          </div>
        </Modal>
      )}
    </>
  );
}
