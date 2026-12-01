import { useState, useEffect } from 'react';
import { Link, useLocation, useNavigate } from 'react-router-dom';
import { Menu, X, Heart, ChevronRight } from 'lucide-react';

export default function Navbar() {
  const [isOpen, setIsOpen] = useState(false);
  const [scrolled, setScrolled] = useState(false);
  const location = useLocation();
  const navigate = useNavigate();

  useEffect(() => {
    const handleScroll = () => setScrolled(window.scrollY > 20);
    window.addEventListener('scroll', handleScroll);
    return () => window.removeEventListener('scroll', handleScroll);
  }, []);

  useEffect(() => {
    setIsOpen(false);
  }, [location]);

  const handleSectionClick = (e, sectionId) => {
    e.preventDefault();
    if (location.pathname !== '/') {
      navigate('/', { state: { scrollTo: sectionId } });
    } else {
      const el = document.getElementById(sectionId);
      if (el) el.scrollIntoView({ behavior: 'smooth' });
    }
  };

  const navLinks = [
    { label: 'Home', href: '/' },
    { label: 'About', href: '#about', section: 'about' },
    { label: 'How It Works', href: '#how-it-works', section: 'how-it-works' },
  ];

  return (
    <nav
      className={`fixed top-0 left-0 right-0 z-50 transition-all duration-300 ${
        scrolled
          ? 'bg-white/95 backdrop-blur-md shadow-sm border-b border-gray-100'
          : 'bg-transparent'
      }`}
    >
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="flex items-center justify-between h-16 md:h-18">
          {/* Logo */}
          <Link to="/" className="flex items-center gap-2 group">
            <div className="w-9 h-9 bg-brand-blue rounded-lg flex items-center justify-center group-hover:bg-blue-700 transition-colors">
              <Heart className="w-5 h-5 text-white" />
            </div>
            <span className="text-xl font-bold text-navy">
              Vital<span className="text-brand-blue">Moment</span>
            </span>
          </Link>

          {/* Desktop nav */}
          <div className="hidden md:flex items-center gap-1">
            {navLinks.map((link) => (
              <a
                key={link.label}
                href={link.href}
                onClick={
                  link.section
                    ? (e) => handleSectionClick(e, link.section)
                    : undefined
                }
                className="px-4 py-2 text-sm font-medium text-content-secondary hover:text-navy rounded-lg hover:bg-gray-50 transition-colors"
              >
                {link.label}
              </a>
            ))}
            <Link
              to="/login"
              className="px-4 py-2 text-sm font-medium text-content-secondary hover:text-navy rounded-lg hover:bg-gray-50 transition-colors ml-2"
            >
              Login
            </Link>
            <Link
              to="/register"
              className="ml-2 inline-flex items-center gap-1 px-5 py-2.5 bg-brand-blue text-white text-sm font-semibold rounded-lg hover:bg-blue-700 transition-colors"
            >
              Get Started
              <ChevronRight className="w-4 h-4" />
            </Link>
          </div>

          {/* Mobile toggle */}
          <button
            onClick={() => setIsOpen(!isOpen)}
            className="md:hidden p-2 rounded-lg text-content-secondary hover:bg-gray-100 transition-colors"
            aria-label="Toggle menu"
          >
            {isOpen ? <X className="w-5 h-5" /> : <Menu className="w-5 h-5" />}
          </button>
        </div>
      </div>

      {/* Mobile menu */}
      {isOpen && (
        <div className="md:hidden bg-white border-t border-gray-100 shadow-lg">
          <div className="px-4 py-4 space-y-1">
            {navLinks.map((link) => (
              <a
                key={link.label}
                href={link.href}
                onClick={
                  link.section
                    ? (e) => handleSectionClick(e, link.section)
                    : undefined
                }
                className="block px-4 py-3 text-sm font-medium text-content-secondary hover:text-navy rounded-lg hover:bg-gray-50"
              >
                {link.label}
              </a>
            ))}
            <Link
              to="/login"
              className="block px-4 py-3 text-sm font-medium text-content-secondary hover:text-navy rounded-lg hover:bg-gray-50"
            >
              Login
            </Link>
            <Link
              to="/register"
              className="block mt-2 text-center px-4 py-3 bg-brand-blue text-white text-sm font-semibold rounded-lg hover:bg-blue-700"
            >
              Get Started
            </Link>
          </div>
        </div>
      )}
    </nav>
  );
}
