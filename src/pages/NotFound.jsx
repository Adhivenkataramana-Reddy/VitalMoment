import { Link } from 'react-router-dom';
import { Home, LayoutDashboard, AlertCircle } from 'lucide-react';

export default function NotFound() {
  return (
    <div className="min-h-screen bg-surface flex items-center justify-center p-6">
      <div className="card max-w-md w-full text-center py-10">
        <div className="w-14 h-14 rounded-2xl bg-blue-50 text-brand-blue flex items-center justify-center mx-auto mb-5">
          <AlertCircle className="w-7 h-7" />
        </div>
        <p className="text-sm font-semibold text-brand-blue uppercase tracking-wider mb-1">
          404 Error
        </p>
        <h1 className="text-2xl font-bold text-navy mb-2">Page Not Found</h1>
        <p className="text-sm text-content-secondary mb-6">
          The page you are looking for does not exist or has been moved.
        </p>
        <div className="flex flex-wrap justify-center gap-3">
          <Link to="/" className="btn-primary text-sm gap-2">
            <Home className="w-4 h-4" />
            Go Home
          </Link>
          <Link to="/dashboard" className="btn-outline text-sm gap-2">
            <LayoutDashboard className="w-4 h-4" />
            Dashboard
          </Link>
        </div>
      </div>
    </div>
  );
}
