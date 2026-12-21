import Hero from '../components/home/Hero';
import ValueProps from '../components/home/ValueProps';
import FeaturedProperties from '../components/home/FeaturedProperties';
import AboutSection from '../components/home/AboutSection';

export default function HomePage() {
  return (
    <>
      <Hero />
      <FeaturedProperties />
      <ValueProps />
      <AboutSection />
    </>
  );
}
