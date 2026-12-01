import { Link } from 'react-router-dom';
import {
  Camera,
  ScanSearch,
  Hand,
  CheckCircle,
  Compass,
  Code2,
  Eye,
  Brain,
  Cpu,
  ArrowRight,
  ChevronRight,
} from 'lucide-react';
import FeatureCard from '../components/FeatureCard';

const steps = [
  {
    icon: Camera,
    title: 'Camera Observation',
    description: 'The system observes the emergency scene through a webcam feed in real time.',
    accent: 'blue',
  },
  {
    icon: ScanSearch,
    title: 'Wound Detection',
    description: 'YOLOv8 locates visible wound regions and defines the target area of interest.',
    accent: 'teal',
  },
  {
    icon: Hand,
    title: 'Hand Tracking',
    description: 'MediaPipe extracts 21 hand landmarks to understand hand posture and proximity.',
    accent: 'navy',
  },
  {
    icon: CheckCircle,
    title: 'Action Verification',
    description: 'Semantic state checks verify whether the hand is placed correctly over the wound.',
    accent: 'green',
  },
  {
    icon: Compass,
    title: 'Adaptive Guidance',
    description: 'The protocol engine advances and displays the next first-aid step only when verified.',
    accent: 'amber',
  },
];

const architectureStages = [
  { label: 'Webcam Input Stream', detail: 'Captures live RGB frames via browser or OpenCV' },
  { label: 'YOLOv8 Wound Detection', detail: 'Identifies bounding region of visible external injury' },
  { label: 'MediaPipe Hand Tracking', detail: 'Tracks hand landmarks and spatial position' },
  { label: 'Semantic State Builder', detail: 'Combines wound coordinates and hand proximity' },
  { label: 'Action Verifier', detail: 'Confirms sustained physical action over target zone' },
  { label: 'First-Aid Protocol Engine', detail: 'State machine managing procedural transitions' },
  { label: 'Adaptive Guidance Output', detail: 'Displays clear next instruction to the user' },
];

const stack = [
  { icon: Code2, name: 'Python', desc: 'Backend inference & protocol logic' },
  { icon: Eye, name: 'OpenCV', desc: 'Frame processing & overlays' },
  { icon: ScanSearch, name: 'YOLOv8', desc: 'Real-time wound localization' },
  { icon: Hand, name: 'MediaPipe', desc: 'High-speed hand landmark tracking' },
  { icon: Brain, name: 'Artificial Intelligence', desc: 'Action verification heuristics' },
  { icon: Cpu, name: 'React & Tailwind', desc: 'Responsive interactive UI' },
];

export default function HowItWorks() {
  return (
    <div className="space-y-8 max-w-7xl mx-auto">
      {/* Intro */}
      <div className="card flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <p className="text-xs font-semibold uppercase tracking-wider text-brand-blue mb-1">
            System Guide
          </p>
          <h2 className="text-2xl font-bold text-navy mb-1">How VitalMoment Works</h2>
          <p className="text-sm text-content-secondary max-w-2xl">
            Unlike static instruction checklists, VitalMoment verifies physical actions through
            computer vision before advancing through emergency first-aid steps.
          </p>
        </div>
        <Link to="/assistance" className="btn-primary text-sm gap-2 flex-shrink-0">
          Try Live Assistance
          <ArrowRight className="w-4 h-4" />
        </Link>
      </div>

      {/* 5-step pipeline */}
      <div>
        <h3 className="text-lg font-semibold text-navy mb-4">Five-Step Adaptive Pipeline</h3>
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-5 gap-5">
          {steps.map((step, i) => (
            <div key={step.title} className="relative h-full">
              <FeatureCard
                icon={step.icon}
                title={step.title}
                description={step.description}
                accent={step.accent}
                badge={i + 1}
                className="p-5"
              />
              {i < steps.length - 1 && (
                <div
                  aria-hidden="true"
                  className="hidden xl:flex items-center justify-center absolute top-1/2 -translate-y-1/2 left-full w-5 pointer-events-none z-10"
                >
                  <ChevronRight className="w-4 h-4 text-brand-blue/50" />
                </div>
              )}
            </div>
          ))}
        </div>
      </div>

      {/* Architecture + Tech Stack */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="card">
          <h3 className="text-lg font-semibold text-navy mb-4">System Architecture</h3>
          <div className="space-y-1">
            {architectureStages.map((stage, index) => (
              <div key={stage.label}>
                <div className="flex items-start gap-3 p-3 rounded-xl bg-surface">
                  <span className="w-7 h-7 rounded-lg bg-brand-blue text-white text-xs font-bold flex items-center justify-center flex-shrink-0">
                    {index + 1}
                  </span>
                  <div className="min-w-0">
                    <p className="text-sm font-semibold text-navy">{stage.label}</p>
                    <p className="text-xs text-content-secondary">{stage.detail}</p>
                  </div>
                </div>
                {index < architectureStages.length - 1 && (
                  <div className="ml-6 h-3 border-l-2 border-dashed border-gray-200" />
                )}
              </div>
            ))}
          </div>
        </div>

        <div className="card">
          <h3 className="text-lg font-semibold text-navy mb-4">Core Technologies</h3>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            {stack.map((item) => (
              <div
                key={item.name}
                className="p-4 rounded-xl bg-surface border border-gray-100 flex items-start gap-3"
              >
                <div className="w-10 h-10 rounded-lg bg-white border border-gray-100 flex items-center justify-center flex-shrink-0">
                  <item.icon className="w-5 h-5 text-brand-blue" />
                </div>
                <div className="min-w-0">
                  <p className="text-sm font-semibold text-navy">{item.name}</p>
                  <p className="text-xs text-content-secondary">{item.desc}</p>
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
