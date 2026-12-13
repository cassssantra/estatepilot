import { useEffect, useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { ArrowDown, ArrowUp, Search } from 'lucide-react';
import { api } from '../api/endpoints';
import { useAsync, useDebounced } from '../lib/useAsync';
import { AsyncBoundary, CategoryBadge, ConsentBadge, PageHeader, Pagination, ScoreBar, StatusBadge } from '../components/ui';
import { LEAD_SORT_FIELDS, LEAD_STATUSES, timelineLabel } from '../api/contract';
import { budget, dateOnly, orDash, titleCase } from '../lib/format';

const PAGE_SIZE = 15;

// `key` doubles as the contract's sort_by value; only score, created_at, updated_at and budget_max are sortable.
const COLUMNS: { key: string; label: string; sortable?: boolean }[] = [
  { key: 'name', label: 'Lead' },
  { key: 'score', label: 'Score', sortable: true },
  { key: 'category', label: 'Temp.' },
  { key: 'consent', label: 'Follow-up consent' },
  { key: 'intent', label: 'Intent' },
  { key: 'status', label: 'Status' },
  { key: 'budget_max', label: 'Budget', sortable: true },
  { key: 'location', label: 'Location' },
  { key: 'timeline', label: 'Timeline' },
  { key: 'created_at', label: 'Created', sortable: true },
  { key: 'updated_at', label: 'Updated', sortable: true },
];
const isSortField = (v: string | null): v is string => !!v && (LEAD_SORT_FIELDS as readonly string[]).includes(v);

export default function Leads() {
  const [sp, setSp] = useSearchParams();
  const [searchText, setSearchText] = useState(sp.get('search') ?? '');
  const search = useDebounced(searchText);
  const category = sp.get('category') ?? '';
  const intent = sp.get('intent') ?? '';
  const consent = sp.get('consent') ?? '';
  const status = sp.get('status') ?? '';
  const sortParam = sp.get('sort');
  const sort = isSortField(sortParam) ? sortParam : 'created_at';
  const order: 'asc' | 'desc' = sp.get('order') === 'asc' ? 'asc' : 'desc';
  const page = Number(sp.get('page') ?? 1) || 1;

  const set = (patch: Record<string, string>, resetPage = true) => {
    const next = new URLSearchParams(sp);
    for (const [k, v] of Object.entries(patch)) (v ? next.set(k, v) : next.delete(k));
    if (resetPage) next.delete('page');
    setSp(next, { replace: true });
  };

  useEffect(() => {
    if ((sp.get('search') ?? '') !== search) set({ search });
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [search]);

  const { data, loading, error, reload } = useAsync(
    () =>
      api.leads({
        page,
        pageSize: PAGE_SIZE,
        search: sp.get('search') ?? '',
        sort,
        order,
        category,
        intent,
        status,
        follow_up_consent: consent,
      }),
    [page, sp.get('search'), sort, order, category, intent, status, consent],
  );

  const toggleSort = (key: string) => {
    if (sort === key) set({ order: order === 'asc' ? 'desc' : 'asc' }, false);
    else set({ sort: key, order: 'desc' }, false);
  };

  return (
    <>
      <PageHeader title="Leads" subtitle="Temperature reflects qualification score. Consent reflects explicit permission to follow up — they are independent." />

      <div className="card mb-4 grid gap-3 p-4 sm:grid-cols-2 lg:grid-cols-5">
        <div className="relative sm:col-span-2 lg:col-span-1">
          <label htmlFor="lead-search" className="sr-only">
            Search leads
          </label>
          <Search className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-muted" aria-hidden />
          <input id="lead-search" className="input pl-9" placeholder="Search leads…" value={searchText} onChange={(e) => setSearchText(e.target.value)} />
        </div>
        <label className="sr-only" htmlFor="f-cat">Temperature</label>
        <select id="f-cat" className="input" value={category} onChange={(e) => set({ category: e.target.value })}>
          <option value="">All temperatures</option>
          <option>Hot</option>
          <option>Warm</option>
          <option>Cold</option>
        </select>
        <label className="sr-only" htmlFor="f-int">Intent</label>
        <select id="f-int" className="input" value={intent} onChange={(e) => set({ intent: e.target.value })}>
          <option value="">All intents</option>
          <option value="buy">Buy</option>
          <option value="rent">Rent</option>
          <option value="sell">Sell</option>
          <option value="unknown">Unknown</option>
        </select>
        <label className="sr-only" htmlFor="f-status">Status</label>
        <select id="f-status" className="input" value={status} onChange={(e) => set({ status: e.target.value })}>
          <option value="">All statuses</option>
          {LEAD_STATUSES.map((s) => <option key={s} value={s}>{titleCase(s)}</option>)}
        </select>
        <label className="sr-only" htmlFor="f-con">Consent</label>
        <select id="f-con" className="input" value={consent} onChange={(e) => set({ consent: e.target.value })}>
          <option value="">Any consent state</option>
          <option value="true">Follow-up allowed</option>
          <option value="false">No consent</option>
        </select>
      </div>

      <div className="card overflow-hidden">
        <AsyncBoundary loading={loading} error={error} onRetry={reload} empty={!data || data.items.length === 0} emptyTitle="No leads match" emptyHint={search || category || intent || status || consent ? 'Adjust or clear the filters.' : 'Leads appear here once visitors chat with the assistant.'}>
          <div className="overflow-x-auto">
            <table className="w-full min-w-[1180px]">
              <thead className="border-b border-slate-600/60">
                <tr>
                  {COLUMNS.map((c) => (
                    <th key={c.key} className="th" aria-sort={c.sortable && sort === c.key ? (order === 'asc' ? 'ascending' : 'descending') : undefined}>
                      {c.sortable ? (
                        <button className="inline-flex items-center gap-1 uppercase hover:text-warm" onClick={() => toggleSort(c.key)}>
                          {c.label}
                          {sort === c.key && (order === 'asc' ? <ArrowUp className="h-3 w-3" /> : <ArrowDown className="h-3 w-3" />)}
                        </button>
                      ) : (
                        c.label
                      )}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-600/50">
                {data?.items.map((l) => (
                  <tr key={l.id} className="hover:bg-slate/40">
                    <td className="td">
                      <Link to={`/leads/${l.id}`} className="font-semibold text-electric hover:underline">
                        {l.name ?? 'Anonymous visitor'}
                      </Link>
                    </td>
                    <td className="td"><ScoreBar score={l.score} /></td>
                    <td className="td"><CategoryBadge category={l.category} /></td>
                    <td className="td"><ConsentBadge consent={l.followUpConsent} /></td>
                    <td className="td capitalize">{l.intent}</td>
                    <td className="td whitespace-nowrap"><StatusBadge status={l.status} /></td>
                    <td className="td whitespace-nowrap">{budget(l.budgetMin, l.budgetMax)}</td>
                    <td className="td">{orDash(l.preferredLocation)}</td>
                    <td className="td whitespace-nowrap">{l.timeline ? timelineLabel(l.timeline) : '—'}</td>
                    <td className="td whitespace-nowrap text-muted">{dateOnly(l.createdAt)}</td>
                    <td className="td whitespace-nowrap text-muted">{dateOnly(l.updatedAt)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          {data && <Pagination page={data.page} pageSize={data.pageSize} total={data.total} totalPages={data.totalPages} onPage={(p) => set({ page: String(p) }, false)} />}
        </AsyncBoundary>
      </div>
    </>
  );
}
