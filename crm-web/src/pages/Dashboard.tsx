import { useMemo } from 'react';
import { Link } from 'react-router-dom';
import { Bar, BarChart, CartesianGrid, Cell, Line, LineChart, Pie, PieChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import { api } from '../api/endpoints';
import { MAX_PAGE_SIZE } from '../api/contract';
import { useAsync } from '../lib/useAsync';
import { leadTrend, recentActivity } from '../lib/derive';
import { AsyncBoundary, CategoryBadge, ConsentBadge, ErrorState, Loading, PageHeader, ScoreBar, StatCard, StatusBadge } from '../components/ui';
import { budget, dateTime, DASH, orDash, titleCase } from '../lib/format';

const CAT_COLORS = { Hot: '#F0766A', Warm: '#E0B04F', Cold: '#70D7F2' } as const;
const axis = { stroke: '#9AA9BA', fontSize: 12 };
const tip = { contentStyle: { background: '#0B1728', border: '1px solid #22374F', borderRadius: 8, color: '#F7F8FA' } };

const n = (v: number | null) => (v === null ? DASH : v);

/** Small in-card message for loading / error / empty panels. */
function PanelNote({ children, tone = 'muted', onRetry }: { children: string; tone?: 'muted' | 'error'; onRetry?: () => void }) {
  return (
    <div className="p-6 text-center text-sm" role={tone === 'error' ? 'alert' : undefined}>
      <p className={tone === 'error' ? 'text-red-200' : 'text-muted'}>{children}</p>
      {onRetry && <button className="btn-ghost mt-3" onClick={onRetry}>Retry</button>}
    </div>
  );
}

export default function Dashboard() {
  const ov = useAsync(() => api.overview(), []);
  const st = useAsync(() => api.leadStats(), []);
  // The contract has no trend or activity endpoint: both panels are derived from real records.
  const recentLeads = useAsync(() => api.leads({ page: 1, pageSize: MAX_PAGE_SIZE, sort: 'created_at', order: 'desc' }), []);
  const recentConvs = useAsync(() => api.conversations({ page: 1, pageSize: 5 }), []);

  const trend = useMemo(() => leadTrend(recentLeads.data?.items ?? []), [recentLeads.data]);
  const activity = useMemo(
    () => recentActivity(recentLeads.data?.items ?? ov.data?.recentLeads ?? [], recentConvs.data?.items ?? [], ov.data?.upcomingAppointments ?? []),
    [recentLeads.data, recentConvs.data, ov.data],
  );

  if (ov.loading && !ov.data) return <Loading label="Loading dashboard…" />;
  if (ov.error) return <ErrorState message={ov.error} onRetry={ov.reload} />;
  const o = ov.data!;
  const s = st.data;

  const { hot, warm, cold, totalLeads: total } = o;
  const consent = s?.consentedCount ?? null;
  const avgScore = o.averageLeadScore ?? s?.averageScore ?? null;
  const byIntent = (o.leadsByIntent.length ? o.leadsByIntent : (s?.byIntent ?? [])).map((x) => ({ ...x, label: titleCase(x.label) }));
  const byStatus = s?.byStatus ?? [];
  const pie = [
    { name: 'Hot', value: hot ?? 0 },
    { name: 'Warm', value: warm ?? 0 },
    { name: 'Cold', value: cold ?? 0 },
  ] as const;
  const pieEmpty = pie.every((p) => p.value === 0);
  const trendCapped = !!recentLeads.data && recentLeads.data.total > recentLeads.data.items.length;

  return (
    <>
      <PageHeader title="Dashboard" subtitle={o.demoDisclaimer ?? 'Live figures from the Skyline Realty demo backend.'} />

      <div className="grid grid-cols-2 gap-4 lg:grid-cols-5">
        <StatCard label="Total leads" value={n(total)} />
        <StatCard label="Hot" value={n(hot)} accent="text-red-300" />
        <StatCard label="Warm" value={n(warm)} accent="text-amber-200" />
        <StatCard label="Cold" value={n(cold)} accent="text-cyan-soft" />
        <StatCard label="Upcoming visits" value={n(o.upcomingAppointmentsCount)} hint={consent !== null ? `${consent} leads allow follow-up` : undefined} />
      </div>

      <div className="mt-4 grid grid-cols-2 gap-4 lg:grid-cols-4">
        <StatCard label="Avg. lead score" value={avgScore === null ? DASH : avgScore.toFixed(1)} hint="Out of 100" />
        <StatCard label="Properties" value={n(o.totalProperties)} />
        <StatCard label="Available now" value={n(o.availableProperties)} accent="text-emerald-300" />
        <StatCard label="Conversations" value={n(o.totalConversations)} />
      </div>

      <div className="mt-6 grid gap-4 lg:grid-cols-3">
        <section className="card p-4 lg:col-span-2" aria-label="Lead trend">
          <h2 className="mb-1 text-sm font-bold">Lead trend</h2>
          <p className="mb-3 text-xs text-muted">
            New leads per day, counted from lead records{trendCapped ? ` (latest ${recentLeads.data!.items.length} of ${recentLeads.data!.total})` : ''}.
          </p>
          {recentLeads.error ? (
            <PanelNote tone="error" onRetry={recentLeads.reload}>{recentLeads.error}</PanelNote>
          ) : recentLeads.loading && !recentLeads.data ? (
            <PanelNote>Loading…</PanelNote>
          ) : trend.length === 0 ? (
            <PanelNote>No leads yet, so there is no trend to show.</PanelNote>
          ) : (
            <div className="h-64" role="img" aria-label="Line chart of new leads over time">
              <ResponsiveContainer>
                <LineChart data={trend}>
                  <CartesianGrid stroke="#17283D" vertical={false} />
                  <XAxis dataKey="label" {...axis} tickLine={false} />
                  <YAxis allowDecimals={false} {...axis} tickLine={false} axisLine={false} width={32} />
                  <Tooltip {...tip} />
                  <Line type="monotone" dataKey="value" name="Leads" stroke="#438BFF" strokeWidth={2.5} dot={{ r: 3, fill: '#438BFF' }} />
                </LineChart>
              </ResponsiveContainer>
            </div>
          )}
        </section>

        <section className="card p-4" aria-label="Temperature breakdown">
          <h2 className="mb-3 text-sm font-bold">Hot / Warm / Cold</h2>
          {pieEmpty ? (
            <p className="p-8 text-center text-sm text-muted">No categorised leads yet.</p>
          ) : (
            <>
              <div className="h-48" role="img" aria-label={`Hot ${hot}, Warm ${warm}, Cold ${cold}`}>
                <ResponsiveContainer>
                  <PieChart>
                    <Pie data={pie as unknown as object[]} dataKey="value" nameKey="name" innerRadius={48} outerRadius={78} stroke="#0B1728" paddingAngle={2}>
                      {pie.map((p) => (
                        <Cell key={p.name} fill={CAT_COLORS[p.name]} />
                      ))}
                    </Pie>
                    <Tooltip {...tip} />
                  </PieChart>
                </ResponsiveContainer>
              </div>
              <ul className="mt-2 flex justify-center gap-4 text-xs text-muted">
                {pie.map((p) => (
                  <li key={p.name} className="flex items-center gap-1.5">
                    <span className="h-2.5 w-2.5 rounded-sm" style={{ background: CAT_COLORS[p.name] }} /> {p.name} {p.value}
                  </li>
                ))}
              </ul>
            </>
          )}
        </section>
      </div>

      <div className="mt-4 grid gap-4 lg:grid-cols-3">
        <section className="card p-4" aria-label="Leads by intent">
          <h2 className="mb-3 text-sm font-bold">Leads by intent</h2>
          {byIntent.length === 0 ? (
            <PanelNote>No intent data.</PanelNote>
          ) : (
            <div className="h-48" role="img" aria-label="Bar chart of leads by intent">
              <ResponsiveContainer>
                <BarChart data={byIntent} layout="vertical" margin={{ left: 8 }}>
                  <XAxis type="number" allowDecimals={false} {...axis} tickLine={false} axisLine={false} />
                  <YAxis type="category" dataKey="label" {...axis} tickLine={false} axisLine={false} width={72} />
                  <Tooltip {...tip} cursor={{ fill: '#17283D' }} />
                  <Bar dataKey="value" name="Leads" fill="#438BFF" radius={[0, 4, 4, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          )}
        </section>

        <section className="card lg:col-span-2" aria-label="Upcoming appointments">
          <div className="flex items-center justify-between p-4 pb-2">
            <h2 className="text-sm font-bold">Upcoming appointments</h2>
            <Link to="/appointments" className="text-xs text-electric hover:underline">
              View all
            </Link>
          </div>
          <AsyncBoundary loading={false} error={null} empty={o.upcomingAppointments.length === 0} emptyTitle="No upcoming appointments">
            <ul className="divide-y divide-slate-600/50">
              {o.upcomingAppointments.slice(0, 5).map((a) => (
                <li key={a.id} className="flex flex-wrap items-center justify-between gap-2 px-4 py-3 text-sm">
                  <div>
                    <p className="font-semibold">{dateTime(a.start)}</p>
                    <p className="text-xs text-muted">
                      {orDash(a.visitorName)} · {a.propertyTitle ?? (a.propertyId ? 'Property unavailable' : 'No property selected')}
                    </p>
                  </div>
                  <StatusBadge status={a.status} />
                </li>
              ))}
            </ul>
          </AsyncBoundary>
        </section>
      </div>

      <div className="mt-4 grid gap-4 lg:grid-cols-3">
        <section className="card lg:col-span-2" aria-label="Recent leads">
          <div className="flex items-center justify-between p-4 pb-2">
            <h2 className="text-sm font-bold">Recent leads</h2>
            <Link to="/leads" className="text-xs text-electric hover:underline">
              View all
            </Link>
          </div>
          <AsyncBoundary loading={false} error={null} empty={o.recentLeads.length === 0} emptyTitle="No recent leads">
            <div className="overflow-x-auto">
              <table className="w-full">
                <thead>
                  <tr>
                    <th className="th">Lead</th>
                    <th className="th">Score</th>
                    <th className="th">Temp.</th>
                    <th className="th">Consent</th>
                    <th className="th">Budget</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-600/50">
                  {o.recentLeads.slice(0, 6).map((l) => (
                    <tr key={l.id} className="hover:bg-slate/40">
                      <td className="td">
                        <Link to={`/leads/${l.id}`} className="font-semibold text-electric hover:underline">
                          {l.name ?? 'Anonymous visitor'}
                        </Link>
                      </td>
                      <td className="td"><ScoreBar score={l.score} /></td>
                      <td className="td"><CategoryBadge category={l.category} /></td>
                      <td className="td"><ConsentBadge consent={l.followUpConsent} /></td>
                      <td className="td text-muted">{budget(l.budgetMin, l.budgetMax)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </AsyncBoundary>
        </section>

        <section className="card p-4" aria-label="Recent activity">
          <h2 className="mb-1 text-sm font-bold">Recent activity</h2>
          <p className="mb-3 text-xs text-muted">Latest lead, conversation and booking records.</p>
          {activity.length === 0 ? (
            recentLeads.loading || recentConvs.loading ? <PanelNote>Loading…</PanelNote> : <PanelNote>No recent activity.</PanelNote>
          ) : (
            <ul className="space-y-3">
              {activity.map((a) => (
                <li key={a.id} className="border-l-2 border-electric/60 pl-3 text-sm">
                  {a.href ? <Link to={a.href} className="hover:underline">{a.text}</Link> : <p>{a.text}</p>}
                  <p className="text-xs text-muted">{dateTime(a.timestamp)}</p>
                </li>
              ))}
            </ul>
          )}
        </section>
      </div>

      <div className="mt-4 grid gap-4 lg:grid-cols-3">
        <section className="card p-4 lg:col-span-2" aria-label="Properties by locality">
          <h2 className="mb-3 text-sm font-bold">Properties by locality</h2>
          {o.propertiesByLocality.length === 0 ? (
            <PanelNote>No properties in inventory.</PanelNote>
          ) : (
            <div className="h-48" role="img" aria-label="Bar chart of properties by locality">
              <ResponsiveContainer>
                <BarChart data={o.propertiesByLocality}>
                  <CartesianGrid stroke="#17283D" vertical={false} />
                  <XAxis dataKey="label" {...axis} tickLine={false} />
                  <YAxis allowDecimals={false} {...axis} tickLine={false} axisLine={false} width={32} />
                  <Tooltip {...tip} cursor={{ fill: '#17283D' }} />
                  <Bar dataKey="value" name="Properties" fill="#C6A66B" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          )}
        </section>

        <section className="card p-4" aria-label="Lead pipeline">
          <h2 className="mb-3 text-sm font-bold">Lead pipeline</h2>
          {st.error ? (
            <PanelNote tone="error" onRetry={st.reload}>{st.error}</PanelNote>
          ) : st.loading && !s ? (
            <PanelNote>Loading…</PanelNote>
          ) : byStatus.length === 0 ? (
            <PanelNote>No status breakdown reported.</PanelNote>
          ) : (
            <ul className="space-y-2 text-sm">
              {byStatus.map((x) => (
                <li key={x.label} className="flex items-center justify-between">
                  <Link to={`/leads?status=${encodeURIComponent(x.label)}`} className="hover:underline"><StatusBadge status={x.label} /></Link>
                  <span className="font-semibold tabular-nums">{x.value}</span>
                </li>
              ))}
            </ul>
          )}
        </section>
      </div>
    </>
  );
}
