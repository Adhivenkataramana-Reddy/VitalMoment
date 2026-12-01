import { Link } from 'react-router-dom';
import { Heart } from 'lucide-react';

export default function Footer() {
  const currentYear = new Date().getFullYear();

  return (
    <footer className="bg-navy text-white">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-16">
        <div className="grid grid-cols-1 md:grid-cols-3 gap-10">
          {/* Brand */}
          <div className="md:col-span-2">
            <Link to="/" className="flex items-center gap-2 mb-4">
              <div className="w-9 h-9 bg-brand-blue rounded-lg flex items-center justify-center">
                <Heart className="w-5 h-5 text-white" />
              </div>
              <span className="text-xl font-bold">
                Vital<span className="text-brand-teal">Moment</span>
              </span>
            </Link>
            <p className="text-navy-200 text-sm leading-relaxed max-w-md">
              VitalMoment is an adaptive computer vision-based emergency care system that uses artificial
              intelligence to provide guided first-aid assistance during external injury scenarios.
            </p>
          </div>

          {/* Quick links */}
          <div>
            <h4 className="text-sm font-semibold uppercase tracking-wider text-brand-teal mb-4">
              Quick Links
            </h4>
            <ul className="space-y-2.5">
              {[
                { label: 'Home', to: '/' },
                { label: 'Dashboard', to: '/dashboard' },
                { label: 'How It Works', to: '/how-it-works' },
                { label: 'Login', to: '/login' },
                { label: 'Register', to: '/register' },
              ].map((item) => (
                <li key={item.label}>
                  <Link
                    to={item.to}
                    className="text-sm text-navy-200 hover:text-white transition-colors inline-flex items-center gap-1"
                  >
                    {item.label}
                  </Link>
                </li>
              ))}
            </ul>
          </div>
        </div>

        {/* Disclaimer */}
        <div className="mt-12 pt-8 border-t border-navy-400">
          <div className="bg-navy-600 rounded-lg p-4 mb-6">
            <p className="text-xs text-navy-200 leading-relaxed">
              <span className="font-semibold text-warning">Medical Disclaimer:</span>{' '}
              VitalMoment is an academic AI-assisted prototype. It does not provide medical diagnosis
              and is not a substitute for professional emergency medical assistance. Always call
              emergency services in life-threatening situations.
            </p>
          </div>

          <div className="flex flex-col sm:flex-row items-center justify-between gap-4">
            <p className="text-xs text-navy-300">
              &copy; {currentYear} VitalMoment. Academic Research Project.
            </p>
            <p className="text-xs text-navy-300">
              Built with React, Tailwind CSS &amp; Vite
            </p>
          </div>
        </div>
      </div>
    </footer>
  );
}
