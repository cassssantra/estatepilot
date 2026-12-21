import { Link } from 'react-router-dom';
import { ArrowUpRight } from 'lucide-react';
import { PHOTOS } from '../../lib/assets';

export default function AboutSection() {
  return (
    <section className="about-editorial" aria-labelledby="about-heading">
      <div className="container-x about-grid">
        <div className="about-photo">
          <img src={PHOTOS.interior} alt="Sunlit contemporary home with natural materials and open-plan living" loading="lazy" />
          <div className="about-photo-inset"><img src={PHOTOS.night} alt="Miami city skyline at night" loading="lazy" /></div>
        </div>
        <div className="about-copy">
          <p className="eyebrow">The Skyline approach</p>
          <h2 id="about-heading">A better way<br />to come <em>home.</em></h2>
          <p>Skyline Realty brings the care of a boutique agency together with the precision of modern technology. Get a shortlist matched to your lifestyle, explore the details, and request a private visit — all in one place.</p>
          <p className="text-sm text-muted">Skyline is a fictional agency created to demonstrate an AI-assisted real estate experience. Recommendations and visits use the demo system.</p>
          <Link className="editorial-link" to="/concierge">Start a conversation <ArrowUpRight size={18} aria-hidden /></Link>
        </div>
      </div>
    </section>
  );
}
