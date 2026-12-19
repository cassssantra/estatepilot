import { Navigate, Outlet, useLocation } from 'react-router-dom';
import { Loading } from '../components/ui';
import { useAuth } from './AuthContext';

/** Renders child routes only for a signed-in admin; otherwise redirects to /login. */
export default function RequireAuth() {
  const { username, checking } = useAuth();
  const location = useLocation();
  if (checking) return <Loading />;
  if (!username) return <Navigate to="/login" replace state={{ from: location.pathname + location.search }} />;
  return <Outlet />;
}
