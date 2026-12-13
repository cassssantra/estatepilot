import { CalendarCheck, Compass, ShieldCheck } from 'lucide-react';

const ITEMS = [
  {
    icon: Compass,
    title: 'Ask in plain language',
    body: 'Describe budget, neighbourhood and must-haves. The concierge narrows the search for you.',
  },
  {
    icon: ShieldCheck,
    title: 'Grounded in real inventory',
    body: 'Every recommendation is returned by the Skyline system, never invented by the AI.',
  },
  {
    icon: CalendarCheck,
    title: 'Visits you can trust',
    body: 'A time is only confirmed once our booking service has checked and saved it.',
  },
];

export default function ValueProps() {
  return (
    <section className="border-y border-white/10 bg-deep" aria-label="How it works">
      <div className="container-x grid gap-10 py-16 md:grid-cols-3">
        {ITEMS.map(({ icon: Icon, title, body }) => (
          <div key={title}>
            <Icon className="h-6 w-6 text-cyan-soft" aria-hidden />
            <h3 className="mt-4 text-lg font-semibold">{title}</h3>
            <p className="mt-2 text-sm leading-relaxed text-muted">{body}</p>
          </div>
        ))}
      </div>
    </section>
  );
}
