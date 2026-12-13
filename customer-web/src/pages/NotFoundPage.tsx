import { Link } from 'react-router-dom';

export default function NotFoundPage() {
  return (
    <div className="container-x pb-24 pt-40 text-center">
      <p className="eyebrow">404</p>
      <h1 className="mt-3 text-4xl font-bold">Page not found</h1>
      <Link to="/" className="btn-primary mt-8">
        Back home
      </Link>
    </div>
  );
}
