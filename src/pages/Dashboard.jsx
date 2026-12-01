import { Link } from 'react-router-dom';
import {
  Play,
  Camera,
  ScanSearch,
  Hand,
  Compass,
  ShieldAlert,
  ArrowRight,
  CheckCircle,
  Clock,
  Activity,
  Info,
} from 'lucide-react';
import FeatureCard from '../components/FeatureCard';

const pipelineModules = [
  {
    icon: Camera,
    title: 'Webcam Observation',
    description: 'Browser media stream captures real-time video frames for first-aid scene monitoring.',
    accent: 'blue',
  },
  {
    icon: ScanSearch,
    title: 'YOLOv8 Wound Detection',
    description: 'Detects visible external cuts and bleeding regions to establish spatial context.',
    accent: 'teal',
  },
  {
    icon: Hand,
    title: 'MediaPipe Hand Tracking',
    description: 'Tracks 21 hand landmarks in real time to verify hand placement near the wound.',
    accent: 'navy',
  },
  {
    icon: Compass,
    title: 'Adaptive Protocol Engine',
    description: 'Advances first-aid steps automatically once the required physical action is verified.',
    accent: 'green',
  },
];

const scenarios = [
  {
    id: 'external-bleeding',
    title: 'External Bleeding Control',
    steps: 5,
    status: 'Active Protocol',
    description: 'Guided direct pressure, elevation check, and dressing application.',
  },
  {
    id: 'minor-cut',
    title: 'Minor Cut & Laceration Care',
    steps: 4,
    status: 'Active Protocol',
    description: 'Wound inspection, gentle cleaning guidance, pressure, and sterile covering.',
  },
];

export default function Dashboard() {
  return (
    <div className="space-y-6 max-w-7xl mx-auto">
      {/* Hero Banner */}
      <div className="bg-navy rounded-2xl p-6 sm:p-8 text-white relative overflow-hidden">
        <div className="absolute top-0 right-0 w-64 h-64 bg-brand-blue/20 rounded-full blur-3xl -translate-y-1/2 translate-x-1/4" />
        <div className="relative z-10 flex flex-col lg:flex-row lg:items-center lg:justify-between gap-6">
          <div className="max-w-2xl">
            <div className="inline-flex items-center gap-2 px-3 py-1 bg-white/10 rounded-full text-xs font-semibold text-brand-teal mb-3">
              <Activity className="w-3.5 h-3.5" />
              System Ready &middot; Phase II Prototype
            </div>
            <h2 className="text-2xl sm:text-3xl font-bold mb-2">
              Welcome to VitalMoment Assistance
            </h2>
            <p className="text-navy-200 text-sm sm:text-base leading-relaxed">
              Launch a guided emergency session to activate webcam observation, wound detection,
              and real-time hand-action verification.
            </p>
          </div>

          <div className="flex flex-wrap gap-3 flex-shrink-0">
            <Link to="/assistance" className="btn-primary gap-2">
              <Play className="w-4 h-4" />
              Start Assistance
            </Link>
            <Link
              to="/how-it-works"
              className="inline-flex items-center justify-center gap-2 px-5 py-3 rounded-lg border border-navy-300 text-white hover:bg-white/10 transition-colors text-sm font-semibold"
            >
              <Info className="w-4 h-4" />
              How It Works
            </Link>
          </div>
        </div>
      </div>

      {/* Quick Stats */}
      <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
        <div className="card flex items-center gap-4">
          <div className="w-12 h-12 rounded-xl bg-green-50 text-success flex items-center justify-center flex-shrink-0">
            <CheckCircle className="w-6 h-6" />
          </div>
          <div>
            <p className="text-xs font-medium text-content-secondary uppercase tracking-wider">
              Protocol Engine
            </p>
            <p className="text-lg font-bold text-navy">Ready</p>
          </div>
        </div>

        <div className="card flex items-center gap-4">
          <div className="w-12 h-12 rounded-xl bg-blue-50 text-brand-blue flex items-center justify-center flex-shrink-0">
            <ScanSearch className="w-6 h-6" />
          </div>
          <div>
            <p className="text-xs font-medium text-content-secondary uppercase tracking-wider">
              Active Scenarios
            </p>
            <p className="text-lg font-bold text-navy">2 Protocols</p>
          </div>
        </div>

        <div className="card flex items-center gap-4">
          <div className="w-12 h-12 rounded-xl bg-teal-50 text-brand-teal flex items-center justify-center flex-shrink-0">
            <Clock className="w-6 h-6" />
          </div>
          <div>
            <p className="text-xs font-medium text-content-secondary uppercase tracking-wider">
              Feedback Mode
            </p>
            <p className="text-lg font-bold text-navy">Real-Time CV</p>
          </div>
        </div>
      </div>

      {/* Pipeline Overview */}
      <div>
        <div className="flex items-center justify-between mb-4">
          <h3 className="text-lg font-semibold text-navy">AI Assistance Pipeline</h3>
          <Link
            to="/how-it-works"
            className="text-sm font-medium text-brand-blue hover:text-blue-700 inline-flex items-center gap-1"
          >
            View architecture
            <ArrowRight className="w-4 h-4" />
          </Link>
        </div>
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          {pipelineModules.map((mod) => (
            <FeatureCard
              key={mod.title}
              icon={mod.icon}
              title={mod.title}
              description={mod.description}
              accent={mod.accent}
            />
          ))}
        </div>
      </div>

      {/* Supported Scenarios */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="card">
          <h3 className="text-lg font-semibold text-navy mb-4">Supported First-Aid Protocols</h3>
          <div className="space-y-3">
            {scenarios.map((scenario) => (
              <div
                key={scenario.id}
                className="p-4 rounded-xl bg-surface border border-gray-100 flex flex-col sm:flex-row sm:items-center justify-between gap-3"
              >
                <div>
                  <div className="flex items-center gap-2 mb-1">
                    <h4 className="font-semibold text-navy text-sm">{scenario.title}</h4>
                    <span className="px-2 py-0.5 text-[11px] font-medium bg-green-50 text-success rounded-full">
                      {scenario.steps} steps
                    </span>
                  </div>
                  <p className="text-xs text-content-secondary">{scenario.description}</p>
                </div>
                <Link
                  to={`/assistance?protocol=${scenario.id}`}
                  className="btn-outline text-xs px-3 py-2 flex-shrink-0"
                >
                  Launch
                </Link>
              </div>
            ))}
          </div>
        </div>

        {/* Safety Notice */}
        <div className="card flex flex-col justify-between bg-amber-50/50 border-amber-200/70">
          <div>
            <div className="flex items-center gap-2.5 text-warning mb-3">
              <ShieldAlert className="w-5 h-5" />
              <h3 className="text-lg font-semibold text-navy">Emergency &amp; Prototype Notice</h3>
            </div>
            <p className="text-sm text-content-secondary leading-relaxed mb-4">
              VitalMoment is an academic computer-vision prototype designed to demonstrate adaptive
              procedural guidance for external injuries. It does not provide medical diagnosis and
              must not replace professional emergency responders.
            </p>
            <ul className="space-y-2 text-xs text-content-primary">
              <li className="flex items-center gap-2">
                <span className="w-1.5 h-1.5 rounded-full bg-warning" />
                For severe, arterial, or life-threatening bleeding, call local emergency services immediately.
              </li>
              <li className="flex items-center gap-2">
                <span className="w-1.5 h-1.5 rounded-full bg-warning" />
                Ensure good lighting and clear camera framing during computer vision tracking.
              </li>
            </ul>
          </div>

          <div className="mt-6 pt-4 border-t border-amber-200/60 flex items-center justify-between">
            <span className="text-xs text-content-secondary">Need to adjust camera defaults?</span>
            <Link to="/settings" className="text-xs font-semibold text-brand-blue hover:underline">
              Open Settings &rarr;
            </Link>
          </div>
        </div>
      </div>
    </div>
  );
}
