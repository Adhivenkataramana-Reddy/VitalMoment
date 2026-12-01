import { useEffect } from 'react';
import { Link, useLocation } from 'react-router-dom';
import Navbar from '../components/Navbar';
import Footer from '../components/Footer';
import FeatureCard from '../components/FeatureCard';
import {
  Camera,
  ScanSearch,
  Hand,
  CheckCircle,
  Compass,
  ArrowRight,
  Code2,
  Eye,
  Brain,
  Cpu,
  ChevronRight,
  ShieldCheck,
  Zap,
  Clock,
} from 'lucide-react';

export default function Home() {
  const location = useLocation();

  useEffect(() => {
    if (location.state?.scrollTo) {
      const el = document.getElementById(location.state.scrollTo);
      if (el) {
        setTimeout(() => el.scrollIntoView({ behavior: 'smooth' }), 100);
      }
    }
  }, [location.state]);

  const steps = [
    {
      icon: Camera,
      title: 'Camera Observation',
      description: 'The system observes the emergency scene through a webcam.',
      accent: 'blue',
    },
    {
      icon: ScanSearch,
      title: 'Wound Detection',
      description: 'YOLOv8 identifies the visible wound region.',
      accent: 'teal',
    },
    {
      icon: Hand,
      title: 'Hand Tracking',
      description: "MediaPipe tracks the user's hand landmarks.",
      accent: 'navy',
    },
    {
      icon: CheckCircle,
      title: 'Action Verification',
      description: 'The system checks whether the hand is positioned over the detected wound.',
      accent: 'green',
    },
    {
      icon: Compass,
      title: 'Adaptive Guidance',
      description: 'The protocol engine determines and displays the next instruction.',
      accent: 'amber',
    },
  ];

  const technologies = [
    { icon: Code2, name: 'Python', description: 'Primary programming language' },
    { icon: Eye, name: 'OpenCV', description: 'Video processing & visual feedback' },
    { icon: ScanSearch, name: 'YOLOv8', description: 'Real-time wound detection' },
    { icon: Hand, name: 'MediaPipe', description: 'Hand landmark tracking' },
    { icon: Brain, name: 'Artificial Intelligence', description: 'Intelligent decision making' },
    { icon: Cpu, name: 'Computer Vision', description: 'Visual scene understanding' },
  ];

  return (
    <div className="min-h-screen bg-white">
      <Navbar />

      {/* ===================== HERO ===================== */}
      <section className="relative pt-28 pb-20 md:pt-36 md:pb-28 overflow-hidden">
        {/* Background decoration */}
        <div className="absolute inset-0 bg-gradient-to-br from-surface via-white to-blue-50" />
        <div className="absolute top-20 right-0 w-96 h-96 bg-brand-blue/5 rounded-full blur-3xl" />
        <div className="absolute bottom-10 left-10 w-72 h-72 bg-brand-teal/5 rounded-full blur-3xl" />

        <div className="relative max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="grid lg:grid-cols-2 gap-12 items-center">
            {/* Text */}
            <div className="max-w-xl">
              <div className="inline-flex items-center gap-2 px-3 py-1.5 bg-blue-50 text-brand-blue text-xs font-semibold rounded-full mb-6">
                <Zap className="w-3.5 h-3.5" />
                AI-Powered Emergency Assistance
              </div>

              <h1 className="text-4xl sm:text-5xl lg:text-[3.25rem] font-extrabold text-navy leading-tight mb-6">
                Every Second Matters.{' '}
                <span className="text-brand-blue">Smarter First Aid</span> Assistance.
              </h1>

              <p className="text-lg text-content-secondary leading-relaxed mb-8">
                VitalMoment combines artificial intelligence and computer vision to provide adaptive
                assistance during emergency situations. By observing user actions and verifying
                procedural progress, it helps guide users through essential first-aid steps.
              </p>

              <div className="flex flex-wrap gap-4">
                <Link
                  to="/dashboard"
                  className="btn-primary text-base gap-2"
                >
                  Start Emergency Assistance
                  <ArrowRight className="w-4 h-4" />
                </Link>
                <a
                  href="#how-it-works"
                  onClick={(e) => {
                    e.preventDefault();
                    document.getElementById('how-it-works')?.scrollIntoView({ behavior: 'smooth' });
                  }}
                  className="btn-secondary text-base"
                >
                  Explore How It Works
                </a>
              </div>

              {/* Trust indicators */}
              <div className="flex items-center gap-6 mt-10 text-sm text-content-secondary">
                <div className="flex items-center gap-2">
                  <ShieldCheck className="w-4 h-4 text-success" />
                  <span>AI-Assisted</span>
                </div>
                <div className="flex items-center gap-2">
                  <Clock className="w-4 h-4 text-brand-blue" />
                  <span>Real-Time</span>
                </div>
                <div className="flex items-center gap-2">
                  <Eye className="w-4 h-4 text-brand-teal" />
                  <span>Computer Vision</span>
                </div>
              </div>
            </div>

            {/* Hero visual */}
            <div className="hidden lg:flex justify-center">
              <div className="relative w-full max-w-md">
                {/* Main card */}
                <div className="bg-white rounded-2xl shadow-xl border border-gray-100 p-8">
                  <div className="flex items-center gap-3 mb-6">
                    <div className="w-3 h-3 bg-danger rounded-full" />
                    <div className="w-3 h-3 bg-warning rounded-full" />
                    <div className="w-3 h-3 bg-success rounded-full" />
                  </div>

                  {/* Simulated camera view */}
                  <div className="bg-navy rounded-xl p-6 mb-4">
                    <div className="flex items-center gap-2 mb-3">
                      <Camera className="w-4 h-4 text-brand-teal" />
                      <span className="text-xs text-brand-teal font-medium">Live Camera Feed</span>
                      <span className="ml-auto w-2 h-2 bg-success rounded-full animate-pulse" />
                    </div>
                    <div className="bg-navy-700 rounded-lg h-36 flex items-center justify-center border border-navy-400">
                      <div className="text-center">
                        <ScanSearch className="w-10 h-10 text-brand-teal mx-auto mb-2" />
                        <p className="text-xs text-navy-200">Wound Detection Active</p>
                      </div>
                    </div>
                  </div>

                  {/* Status indicators */}
                  <div className="space-y-2.5">
                    <div className="flex items-center gap-3 p-2.5 bg-green-50 rounded-lg">
                      <CheckCircle className="w-4 h-4 text-success flex-shrink-0" />
                      <span className="text-xs font-medium text-success">Wound region detected</span>
                    </div>
                    <div className="flex items-center gap-3 p-2.5 bg-blue-50 rounded-lg">
                      <Hand className="w-4 h-4 text-brand-blue flex-shrink-0" />
                      <span className="text-xs font-medium text-brand-blue">Hand tracking active</span>
                    </div>
                    <div className="flex items-center gap-3 p-2.5 bg-teal-50 rounded-lg">
                      <Compass className="w-4 h-4 text-brand-teal flex-shrink-0" />
                      <span className="text-xs font-medium text-brand-teal">Guidance: Apply pressure</span>
                    </div>
                  </div>
                </div>

                {/* Decorative elements */}
                <div className="absolute -top-4 -right-4 w-20 h-20 bg-brand-blue/10 rounded-2xl -z-10" />
                <div className="absolute -bottom-4 -left-4 w-16 h-16 bg-brand-teal/10 rounded-xl -z-10" />
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* ===================== HOW IT WORKS ===================== */}
      <section id="how-it-works" className="py-20 bg-surface scroll-mt-16">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="text-center mb-14">
            <p className="text-brand-blue font-semibold text-sm uppercase tracking-wider mb-2">
              Process
            </p>
            <h2 className="section-title mb-4">How VitalMoment Works</h2>
            <p className="section-subtitle">
              A five-step adaptive pipeline that observes, detects, tracks, verifies, and guides.
            </p>
          </div>

          {/* Steps */}
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-6">
            {steps.map((step, i) => (
              <div key={step.title} className="relative h-full">
                <FeatureCard
                  icon={step.icon}
                  title={step.title}
                  description={step.description}
                  accent={step.accent}
                  badge={i + 1}
                  className="p-5 xl:p-6"
                />

                {/* Connecting arrow (desktop only, centered in gap-6 gutter) */}
                {i < steps.length - 1 && (
                  <div
                    aria-hidden="true"
                    className="hidden lg:flex items-center justify-center absolute top-1/2 -translate-y-1/2 left-full w-6 pointer-events-none z-10"
                  >
                    <ChevronRight className="w-5 h-5 text-brand-blue/50" />
                  </div>
                )}
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* ===================== TECHNOLOGY ===================== */}
      <section className="py-20 bg-white">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="text-center mb-14">
            <p className="text-brand-teal font-semibold text-sm uppercase tracking-wider mb-2">
              Technology
            </p>
            <h2 className="section-title mb-4">Built With Leading Technologies</h2>
            <p className="section-subtitle">
              Powered by state-of-the-art AI and computer vision frameworks.
            </p>
          </div>

          <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-5">
            {technologies.map((tech) => (
              <div
                key={tech.name}
                className="card flex flex-col items-center text-center group hover:shadow-md hover:border-gray-200 transition-all"
              >
                <div className="w-12 h-12 bg-surface rounded-xl flex items-center justify-center mb-3 group-hover:bg-blue-50 transition-colors">
                  <tech.icon className="w-6 h-6 text-brand-blue" />
                </div>
                <h3 className="text-sm font-semibold text-navy mb-1">{tech.name}</h3>
                <p className="text-xs text-content-secondary">{tech.description}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* ===================== ABOUT ===================== */}
      <section id="about" className="py-20 bg-surface scroll-mt-16">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="grid lg:grid-cols-2 gap-12 items-center">
            <div>
              <p className="text-brand-blue font-semibold text-sm uppercase tracking-wider mb-2">
                About the Project
              </p>
              <h2 className="section-title mb-6">What Is VitalMoment?</h2>

              <div className="space-y-4 text-content-secondary leading-relaxed">
                <p>
                  VitalMoment is an academic research project that explores how computer vision and
                  artificial intelligence can support users during external injury emergencies —
                  starting with cuts and external bleeding.
                </p>
                <p>
                  Unlike traditional first-aid applications that display only static instructions,
                  VitalMoment actively observes the user through a webcam, detects the wound using
                  YOLOv8, tracks hand positions via MediaPipe, and verifies whether the user is
                  performing the correct first-aid action.
                </p>
                <p>
                  Based on this real-time observation, the system provides adaptive procedural
                  guidance — advancing through first-aid steps only when it confirms the user has
                  completed each required action.
                </p>
              </div>

              <div className="mt-8 grid grid-cols-2 gap-4">
                <div className="p-4 bg-white rounded-xl border border-gray-100">
                  <div className="flex items-center gap-2 mb-2">
                    <Eye className="w-5 h-5 text-brand-blue" />
                    <span className="text-sm font-semibold text-navy">Computer Vision</span>
                  </div>
                  <p className="text-xs text-content-secondary">
                    Real-time wound detection and hand tracking through webcam observation.
                  </p>
                </div>
                <div className="p-4 bg-white rounded-xl border border-gray-100">
                  <div className="flex items-center gap-2 mb-2">
                    <Compass className="w-5 h-5 text-brand-teal" />
                    <span className="text-sm font-semibold text-navy">Adaptive Guidance</span>
                  </div>
                  <p className="text-xs text-content-secondary">
                    Procedural feedback that adapts based on verified user actions.
                  </p>
                </div>
              </div>
            </div>

            {/* Architecture visual */}
            <div className="bg-white rounded-2xl border border-gray-100 shadow-sm p-8">
              <h3 className="text-lg font-semibold text-navy mb-6">System Architecture</h3>
              <div className="space-y-3">
                {[
                  { label: 'Webcam Input', color: 'bg-brand-blue' },
                  { label: 'YOLOv8 Wound Detection', color: 'bg-brand-teal' },
                  { label: 'MediaPipe Hand Tracking', color: 'bg-navy' },
                  { label: 'Semantic State Builder', color: 'bg-brand-blue' },
                  { label: 'Action Verifier', color: 'bg-success' },
                  { label: 'First-Aid Protocol Engine', color: 'bg-brand-teal' },
                  { label: 'Adaptive Guidance Output', color: 'bg-warning' },
                ].map((item, i) => (
                  <div key={item.label}>
                    <div className="flex items-center gap-3">
                      <div className={`w-8 h-8 ${item.color} rounded-lg flex items-center justify-center text-white text-xs font-bold flex-shrink-0`}>
                        {i + 1}
                      </div>
                      <div className="flex-1 p-3 bg-surface rounded-lg">
                        <span className="text-sm font-medium text-navy">{item.label}</span>
                      </div>
                    </div>
                    {i < 6 && (
                      <div className="ml-4 h-4 border-l-2 border-dashed border-gray-200" />
                    )}
                  </div>
                ))}
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* ===================== CTA ===================== */}
      <section className="py-20 bg-navy">
        <div className="max-w-3xl mx-auto px-4 sm:px-6 text-center">
          <h2 className="text-3xl md:text-4xl font-bold text-white mb-4">
            Ready to Experience Intelligent Emergency Assistance?
          </h2>
          <p className="text-navy-200 text-lg mb-8">
            Sign up and explore how computer vision can guide first-aid procedures in real time.
          </p>
          <div className="flex flex-wrap justify-center gap-4">
            <Link to="/register" className="btn-primary text-base gap-2">
              Create Your Account
              <ArrowRight className="w-4 h-4" />
            </Link>
            <Link to="/login" className="btn-outline text-base text-white border-navy-200 hover:border-white hover:text-white">
              Sign In
            </Link>
          </div>
        </div>
      </section>

      <Footer />
    </div>
  );
}
