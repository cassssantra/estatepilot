import { CalendarCheck, Compass, ShieldCheck, Sparkles, ArrowUpRight } from 'lucide-react';
import { Link } from 'react-router-dom';

const ITEMS = [
  { icon: Compass, title: 'Discover', body: 'Tell us about your lifestyle, budget and the neighbourhood you have in mind.' },
  { icon: ShieldCheck, title: 'Find your fit', body: 'Explore residences matched to your preferences from the Skyline demo inventory.' },
  { icon: CalendarCheck, title: 'Make it personal', body: 'Request a private viewing at a time confirmed by our booking system.' },
];

export default function ValueProps() {
  return (
    <section className="journey-section" aria-labelledby="journey-heading">
      <div className="container-x">
        <div className="section-heading">
          <div><p className="eyebrow"><Sparkles size={15} aria-hidden /> Powered by thoughtful technology</p><h2 id="journey-heading">Your search. <em>Simplified.</em></h2></div>
          <Link to="/concierge" className="editorial-link">Discover the concierge <ArrowUpRight size={18} aria-hidden /></Link>
        </div>
        <div className="journey-grid">
          {ITEMS.map(({ icon: Icon, title, body }) => (
            <div className="journey-card" key={title}><Icon size={30} strokeWidth={1.5} aria-hidden /><h3>{title}</h3><p>{body}</p></div>
          ))}
        </div>
      </div>
    </section>
  );
}
