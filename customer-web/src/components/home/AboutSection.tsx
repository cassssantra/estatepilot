/** Agency credibility content. Fictional by design — no invented verifiable claims about real firms. */
const STATS = [
  { value: 'Fictional', label: 'Demo agency' },
  { value: 'Miami', label: 'Market focus' },
  { value: 'AI-assisted', label: 'Concierge service' },
];

export default function AboutSection() {
  return (
    <section className="container-x pb-24 pt-8" aria-labelledby="about-heading">
      <div className="grid gap-10 rounded-[2rem] border border-white/10 bg-deep p-8 sm:p-12 lg:grid-cols-2">
        <div>
          <p className="eyebrow">About Skyline Realty</p>
          <h2 id="about-heading" className="mt-3 text-3xl font-bold tracking-tight sm:text-4xl">
            Considered service, modern tools.
          </h2>
          <p className="mt-5 leading-relaxed text-muted">
            Skyline Realty is an imagined Miami boutique agency created for this demo. It pairs a human-style
            advisory approach with an AI concierge that handles first questions, shortlists homes from the
            agency inventory and arranges private visits.
          </p>
          <p className="mt-4 leading-relaxed text-muted">
            The assistant never invents listings, prices or availability — it explains what the Skyline system
            returns, and it asks before collecting any personal details.
          </p>
        </div>
        <dl className="grid content-center gap-6 sm:grid-cols-3 lg:grid-cols-1">
          {STATS.map((s) => (
            <div key={s.label} className="border-l border-gold/50 pl-5">
              <dt className="text-xs uppercase tracking-widest text-muted">{s.label}</dt>
              <dd className="mt-1 text-2xl font-bold">{s.value}</dd>
            </div>
          ))}
        </dl>
      </div>
    </section>
  );
}
