import { Link, useNavigate, useParams } from 'react-router-dom';
import { useState } from 'react';
import { ArrowLeft } from 'lucide-react';
import { api } from '../api/endpoints';
import { CONVERSATION_STATUSES } from '../api/contract';
import { useAsync, useDebounced } from '../lib/useAsync';
import { AsyncBoundary, ErrorState, Loading, PageHeader, Pagination, StatusBadge } from '../components/ui';
import { ExtractedSummary, MessageTimeline } from '../components/Timeline';
import { dateTime, orDash, titleCase } from '../lib/format';

const PAGE_SIZE = 15;

function Detail({ id }: { id: string }) {
  const { data, loading, error, reload } = useAsync(() => api.conversation(id), [id]);
  if (loading && !data) return <Loading label="Loading conversation…" />;
  if (error) return <ErrorState message={error} onRetry={reload} />;
  if (!data) return null;
  return (
    <div className="grid gap-4 lg:grid-cols-3">
      <section className="card p-5 lg:col-span-2" aria-label="Message timeline">
        <h2 className="mb-4 text-sm font-bold">Message timeline</h2>
        <MessageTimeline messages={data.messages} />
      </section>
      <aside className="space-y-4">
        <section className="card p-5" aria-label="Qualification summary">
          <h2 className="mb-3 text-sm font-bold">Extracted qualification</h2>
          <ExtractedSummary fields={data.extracted} />
        </section>
        <section className="card p-5 text-sm" aria-label="Details">
          <dl className="space-y-3">
            <div>
              <dt className="label">Lead</dt>
              <dd>{data.leadId ? <Link className="text-electric hover:underline" to={`/leads/${data.leadId}`}>{data.leadName ?? 'Open lead'}</Link> : 'Not linked to a lead'}</dd>
            </div>
            <div><dt className="label">Title</dt><dd>{orDash(data.title)}</dd></div>
            <div><dt className="label">Status</dt><dd><StatusBadge status={data.status} /></dd></div>
            <div><dt className="label">Channel</dt><dd>{data.channel ? titleCase(data.channel) : '—'}</dd></div>
            <div><dt className="label">Started</dt><dd>{dateTime(data.createdAt)}</dd></div>
            <div><dt className="label">Last updated</dt><dd>{dateTime(data.updatedAt)}</dd></div>
          </dl>
        </section>
      </aside>
    </div>
  );
}

export default function Conversations() {
  const { conversationId } = useParams();
  const nav = useNavigate();
  const [page, setPage] = useState(1);
  const [searchText, setSearchText] = useState('');
  const [status, setStatus] = useState('');
  const search = useDebounced(searchText);
  // sort_by is left to the backend default: the contract lists no allowed sort fields for conversations.
  const list = useAsync(() => api.conversations({ page, pageSize: PAGE_SIZE, search, status }), [page, search, status]);

  if (conversationId) {
    return (
      <>
        <button className="mb-4 inline-flex items-center gap-1 text-sm text-muted hover:text-warm" onClick={() => nav('/conversations')}>
          <ArrowLeft className="h-4 w-4" /> Back to conversations
        </button>
        <PageHeader title="Conversation" subtitle={`ID ${conversationId}`} />
        <Detail id={conversationId} />
      </>
    );
  }

  return (
    <>
      <PageHeader title="Conversations" subtitle="Chats between website visitors and the AI assistant (demo data)." />
      <div className="card mb-4 grid gap-3 p-4 sm:grid-cols-3">
        <div className="sm:col-span-2">
          <label htmlFor="c-search" className="sr-only">Search conversations</label>
          <input id="c-search" className="input" placeholder="Search conversations…" value={searchText} onChange={(e) => { setSearchText(e.target.value); setPage(1); }} />
        </div>
        <div>
          <label htmlFor="c-status" className="sr-only">Status</label>
          <select id="c-status" className="input" value={status} onChange={(e) => { setStatus(e.target.value); setPage(1); }}>
            <option value="">All statuses</option>
            {CONVERSATION_STATUSES.map((s) => <option key={s} value={s}>{titleCase(s)}</option>)}
          </select>
        </div>
      </div>

      <div className="card overflow-hidden">
        <AsyncBoundary loading={list.loading} error={list.error} onRetry={list.reload} empty={!list.data || list.data.items.length === 0} emptyTitle={search || status ? 'No conversations match' : 'No conversations yet'} emptyHint={search || status ? 'Adjust or clear the filters.' : 'Chats appear here once visitors talk to the assistant.'}>
          <div className="overflow-x-auto">
            <table className="w-full min-w-[760px]">
              <thead className="border-b border-slate-600/60">
                <tr>
                  <th className="th">Conversation</th>
                  <th className="th">Lead</th>
                  <th className="th">Status</th>
                  <th className="th">Channel</th>
                  <th className="th">Messages</th>
                  <th className="th">Last activity</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-600/50">
                {list.data?.items.map((c) => (
                  <tr key={c.id} className="hover:bg-slate/40">
                    <td className="td">
                      <Link to={`/conversations/${c.id}`} className="font-semibold text-electric hover:underline">
                        {c.title ?? `${c.id.slice(0, 8)}…`}
                      </Link>
                    </td>
                    <td className="td">{c.leadId ? <Link to={`/leads/${c.leadId}`} className="hover:underline">{c.leadName ?? 'View lead'}</Link> : <span className="text-muted">Unlinked</span>}</td>
                    <td className="td"><StatusBadge status={c.status} /></td>
                    <td className="td">{c.channel ? titleCase(c.channel) : '—'}</td>
                    <td className="td tabular-nums">{orDash(c.messageCount)}</td>
                    <td className="td text-muted">{dateTime(c.updatedAt ?? c.createdAt)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          {list.data && <Pagination page={list.data.page} pageSize={list.data.pageSize} total={list.data.total} totalPages={list.data.totalPages} onPage={setPage} />}
        </AsyncBoundary>
      </div>
    </>
  );
}
