import { Link } from 'react-router-dom';
import { ArrowUpRight } from 'lucide-react';
import AboutSection from '../components/home/AboutSection';
import ValueProps from '../components/home/ValueProps';
import { PHOTOS } from '../lib/assets';

export default function AboutPage() {
  return (
    <>
      <section className="interior-banner about-banner">
        <img src={PHOTOS.miami} alt="Miami waterfront skyline" />
        <div className="container-x"><p className="eyebrow">A boutique Miami experience</p><h1>Inspired by<br /><em>the way you live.</em></h1><Link to="/properties" className="editorial-link">Explore the collection <ArrowUpRight size={18} aria-hidden /></Link></div>
      </section>
      <AboutSection />
      <ValueProps />
    </>
  );
}
