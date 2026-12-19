import { lazy, Suspense } from 'react';
import { Route, Routes, Link } from 'react-router-dom';
import Layout from './components/Layout';
import { Loading } from './components/ui';
import RequireAuth from './auth/RequireAuth';

const Login = lazy(() => import('./pages/Login'));
const Dashboard = lazy(() => import('./pages/Dashboard'));
const Leads = lazy(() => import('./pages/Leads'));
const LeadDetail = lazy(() => import('./pages/LeadDetail'));
const Conversations = lazy(() => import('./pages/Conversations'));
const Properties = lazy(() => import('./pages/Properties'));
const Appointments = lazy(() => import('./pages/Appointments'));

function NotFound() {
  return (
    <div className="p-10 text-center">
      <p className="text-lg font-bold">Page not found</p>
      <Link to="/" className="mt-3 inline-block text-electric underline">
        Back to dashboard
      </Link>
    </div>
  );
}

export default function App() {
  return (
    <Suspense fallback={<Loading />}>
      <Routes>
        <Route path="login" element={<Login />} />
        <Route element={<RequireAuth />}>
        <Route element={<Layout />}>
          <Route index element={<Dashboard />} />
          <Route path="leads" element={<Leads />} />
          <Route path="leads/:leadId" element={<LeadDetail />} />
          <Route path="conversations" element={<Conversations />} />
          <Route path="conversations/:conversationId" element={<Conversations />} />
          <Route path="properties" element={<Properties />} />
          <Route path="appointments" element={<Appointments />} />
          <Route path="*" element={<NotFound />} />
        </Route>
        </Route>
      </Routes>
    </Suspense>
  );
}
