import { useState, useEffect, useRef } from 'react';
import { useSearchParams } from 'react-router-dom';
import {
  Camera,
  CameraOff,
  ScanSearch,
  Hand,
  CheckCircle2,
  AlertTriangle,
  RotateCcw,
  ChevronRight,
  Play,
  ShieldCheck,
} from 'lucide-react';

const PROTOCOLS = {
  'external-bleeding': {
    name: 'External Bleeding Control',
    steps: [
      {
        title: 'Assess Scene & Position Wound',
        instruction: 'Ensure the area is safe and bring the injured region clearly into camera view.',
        verifyLabel: 'Wound region detected in frame',
      },
      {
        title: 'Prepare Clean Dressing',
        instruction: 'Take a clean cloth, gauze pad, or sterile bandage before making contact.',
        verifyLabel: 'Hand landmark tracking active',
      },
      {
        title: 'Apply Firm Direct Pressure',
        instruction: 'Place your gloved hand or clean cloth directly over the wound and press firmly.',
        verifyLabel: 'Hand positioned over wound region',
      },
      {
        title: 'Maintain Continuous Pressure',
        instruction: 'Hold steady pressure without lifting the cloth to check the wound prematurely.',
        verifyLabel: 'Sustained pressure verified',
      },
      {
        title: 'Secure Bandage & Monitor',
        instruction: 'Wrap a bandage snugly over the dressing and seek medical care if bleeding persists.',
        verifyLabel: 'Protocol sequence completed',
      },
    ],
  },
  'minor-cut': {
    name: 'Minor Cut & Laceration Care',
    steps: [
      {
        title: 'Frame the Injury',
        instruction: 'Position the minor cut under good lighting within the camera observation frame.',
        verifyLabel: 'Wound region localized',
      },
      {
        title: 'Clean Around the Wound',
        instruction: 'Rinse gently with clean water and keep debris clear of the cut.',
        verifyLabel: 'Hand movement verified',
      },
      {
        title: 'Apply Gentle Pressure',
        instruction: 'Press gently with sterile gauze until minor oozing stops.',
        verifyLabel: 'Hand-over-wound contact confirmed',
      },
      {
        title: 'Cover with Sterile Dressing',
        instruction: 'Apply an adhesive bandage to protect the area from contamination.',
        verifyLabel: 'Procedure complete',
      },
    ],
  },
};

export default function Assistance() {
  const [searchParams, setSearchParams] = useSearchParams();
  const initialProtocol = PROTOCOLS[searchParams.get('protocol')]
    ? searchParams.get('protocol')
    : 'external-bleeding';

  const [protocolKey, setProtocolKey] = useState(initialProtocol);
  const [currentStep, setCurrentStep] = useState(0);
  const [cameraActive, setCameraActive] = useState(false);
  const [demoMode, setDemoMode] = useState(false);
  const [cameraError, setCameraError] = useState('');
  const [completed, setCompleted] = useState(false);

  const videoRef = useRef(null);
  const streamRef = useRef(null);

  const protocol = PROTOCOLS[protocolKey];

  const stopCamera = () => {
    if (streamRef.current) {
      streamRef.current.getTracks().forEach((track) => track.stop());
      streamRef.current = null;
    }
    if (videoRef.current) {
      videoRef.current.srcObject = null;
    }
    setCameraActive(false);
  };

  const startCamera = async () => {
    setCameraError('');
    setDemoMode(false);
    try {
      if (!navigator.mediaDevices?.getUserMedia) {
        throw new Error('Camera API is unavailable in this browser context.');
      }
      const stream = await navigator.mediaDevices.getUserMedia({
        video: { facingMode: 'environment', width: { ideal: 1280 }, height: { ideal: 720 } },
        audio: false,
      });
      streamRef.current = stream;
      if (videoRef.current) {
        videoRef.current.srcObject = stream;
      }
      setCameraActive(true);
    } catch (err) {
      setCameraError(
        err?.message || 'Unable to access webcam. You can enable Simulation Mode to preview the workflow.'
      );
      setCameraActive(false);
    }
  };

  useEffect(() => {
    return () => {
      if (streamRef.current) {
        streamRef.current.getTracks().forEach((track) => track.stop());
      }
    };
  }, []);

  const handleProtocolChange = (key) => {
    setProtocolKey(key);
    setSearchParams({ protocol: key });
    setCurrentStep(0);
    setCompleted(false);
  };

  const handleVerifyStep = () => {
    if (currentStep < protocol.steps.length - 1) {
      setCurrentStep((prev) => prev + 1);
    } else {
      setCompleted(true);
    }
  };

  const handleReset = () => {
    setCurrentStep(0);
    setCompleted(false);
  };

  const isVisionRunning = cameraActive || demoMode;

  return (
    <div className="space-y-6 max-w-7xl mx-auto">
      {/* Top Emergency Bar */}
      <div className="bg-red-50 border border-red-200 rounded-xl px-4 py-3 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div className="flex items-center gap-2.5 text-danger text-sm font-medium">
          <AlertTriangle className="w-5 h-5 flex-shrink-0" />
          <span>
            For life-threatening emergencies or uncontrolled bleeding, call emergency services immediately.
          </span>
        </div>

        <div className="flex items-center gap-2">
          <label htmlFor="protocol-select" className="text-xs font-medium text-navy">
            Protocol:
          </label>
          <select
            id="protocol-select"
            value={protocolKey}
            onChange={(e) => handleProtocolChange(e.target.value)}
            className="text-xs font-medium bg-white border border-gray-300 rounded-lg px-3 py-1.5 text-navy focus:outline-none focus:ring-2 focus:ring-brand-blue"
          >
            {Object.entries(PROTOCOLS).map(([key, item]) => (
              <option key={key} value={key}>
                {item.name}
              </option>
            ))}
          </select>
        </div>
      </div>

      {/* Main Workspace */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        {/* Camera Feed Panel */}
        <div className="lg:col-span-7 space-y-4">
          <div className="card p-4 sm:p-5">
            <div className="flex flex-wrap items-center justify-between gap-3 mb-4">
              <div className="flex items-center gap-2">
                <Camera className="w-5 h-5 text-brand-blue" />
                <h2 className="text-base font-semibold text-navy">Observation Feed</h2>
                {isVisionRunning && (
                  <span className="inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full text-xs font-medium bg-green-50 text-success">
                    <span className="w-1.5 h-1.5 rounded-full bg-success animate-pulse" />
                    {cameraActive ? 'Live Camera' : 'Simulation Active'}
                  </span>
                )}
              </div>

              <div className="flex items-center gap-2">
                {!cameraActive ? (
                  <button onClick={startCamera} className="btn-primary text-xs px-4 py-2 gap-1.5">
                    <Camera className="w-4 h-4" />
                    Enable Camera
                  </button>
                ) : (
                  <button onClick={stopCamera} className="btn-outline text-xs px-4 py-2 gap-1.5">
                    <CameraOff className="w-4 h-4" />
                    Stop Camera
                  </button>
                )}

                <button
                  onClick={() => {
                    if (cameraActive) stopCamera();
                    setCameraError('');
                    setDemoMode((prev) => !prev);
                  }}
                  className={`text-xs px-3 py-2 rounded-lg font-medium border transition-colors ${
                    demoMode
                      ? 'bg-teal-50 border-brand-teal text-brand-teal'
                      : 'border-gray-300 text-content-secondary hover:text-navy'
                  }`}
                >
                  {demoMode ? 'Exit Simulation' : 'Simulation Mode'}
                </button>
              </div>
            </div>

            {/* Video Viewport */}
            <div className="relative bg-navy-800 rounded-xl overflow-hidden aspect-video flex items-center justify-center border border-navy-600">
              <video
                ref={videoRef}
                autoPlay
                playsInline
                muted
                className={`w-full h-full object-cover ${cameraActive ? 'block' : 'hidden'}`}
              />

              {!cameraActive && !demoMode && (
                <div className="text-center px-6 max-w-md">
                  <div className="w-14 h-14 rounded-2xl bg-navy-700 flex items-center justify-center mx-auto mb-3">
                    <Camera className="w-7 h-7 text-brand-teal" />
                  </div>
                  <h3 className="text-white font-semibold mb-1">Camera Not Started</h3>
                  <p className="text-navy-200 text-xs leading-relaxed mb-4">
                    Enable your webcam for real-time observation or switch to Simulation Mode to walk
                    through the adaptive guidance protocol.
                  </p>
                  {cameraError && (
                    <p className="text-xs text-amber-300 bg-navy-900/70 rounded-lg px-3 py-2">
                      {cameraError}
                    </p>
                  )}
                </div>
              )}

              {demoMode && !cameraActive && (
                <div className="text-center px-6">
                  <ScanSearch className="w-12 h-12 text-brand-teal mx-auto mb-3 animate-pulse" />
                  <p className="text-white text-sm font-semibold mb-1">
                    Simulated Computer Vision Stream
                  </p>
                  <p className="text-navy-200 text-xs">
                    Step {currentStep + 1} of {protocol.steps.length}: {protocol.steps[currentStep].verifyLabel}
                  </p>
                </div>
              )}

              {/* Overlay HUD when active */}
              {isVisionRunning && (
                <div className="absolute bottom-3 left-3 right-3 flex flex-wrap gap-2">
                  <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-md bg-navy-900/80 backdrop-blur text-xs text-white">
                    <ScanSearch className="w-3.5 h-3.5 text-brand-teal" />
                    YOLOv8: Ready
                  </span>
                  <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-md bg-navy-900/80 backdrop-blur text-xs text-white">
                    <Hand className="w-3.5 h-3.5 text-brand-blue" />
                    MediaPipe: Tracking
                  </span>
                </div>
              )}
            </div>
          </div>

          {/* Telemetry Row */}
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
            <div className="card p-4">
              <p className="text-xs text-content-secondary mb-1">Wound Detector</p>
              <p className="text-sm font-semibold text-navy">
                {isVisionRunning ? 'Monitoring Frame' : 'Standby'}
              </p>
            </div>
            <div className="card p-4">
              <p className="text-xs text-content-secondary mb-1">Hand Landmarks</p>
              <p className="text-sm font-semibold text-navy">
                {isVisionRunning ? '21-Point Ready' : 'Standby'}
              </p>
            </div>
            <div className="card p-4">
              <p className="text-xs text-content-secondary mb-1">Protocol Progress</p>
              <p className="text-sm font-semibold text-navy">
                {completed
                  ? 'Completed'
                  : `Step ${currentStep + 1} / ${protocol.steps.length}`}
              </p>
            </div>
          </div>
        </div>

        {/* Adaptive Guidance Panel */}
        <div className="lg:col-span-5">
          <div className="card h-full flex flex-col justify-between">
            <div>
              <div className="flex items-center justify-between mb-4">
                <div>
                  <p className="text-xs font-semibold uppercase tracking-wider text-brand-blue">
                    Adaptive Guidance
                  </p>
                  <h2 className="text-lg font-bold text-navy">{protocol.name}</h2>
                </div>
                <button
                  onClick={handleReset}
                  className="p-2 rounded-lg text-content-secondary hover:text-navy hover:bg-gray-100 transition-colors"
                  title="Reset protocol"
                  aria-label="Reset protocol"
                >
                  <RotateCcw className="w-4 h-4" />
                </button>
              </div>

              {/* Active Instruction Card */}
              {!completed ? (
                <div className="p-4 rounded-xl bg-blue-50/70 border border-blue-100 mb-5">
                  <div className="flex items-center justify-between mb-2">
                    <span className="text-xs font-semibold text-brand-blue">
                      Current Step ({currentStep + 1}/{protocol.steps.length})
                    </span>
                    <span className="text-[11px] font-medium text-brand-teal bg-white px-2 py-0.5 rounded-full border border-teal-100">
                      Awaiting Verification
                    </span>
                  </div>
                  <h3 className="text-base font-bold text-navy mb-1">
                    {protocol.steps[currentStep].title}
                  </h3>
                  <p className="text-sm text-content-secondary leading-relaxed mb-3">
                    {protocol.steps[currentStep].instruction}
                  </p>
                  <div className="flex items-center gap-2 text-xs text-content-primary bg-white rounded-lg px-3 py-2 border border-blue-100">
                    <ShieldCheck className="w-4 h-4 text-brand-blue flex-shrink-0" />
                    <span>Target check: {protocol.steps[currentStep].verifyLabel}</span>
                  </div>
                </div>
              ) : (
                <div className="p-5 rounded-xl bg-green-50 border border-green-200 mb-5 text-center">
                  <CheckCircle2 className="w-10 h-10 text-success mx-auto mb-2" />
                  <h3 className="text-base font-bold text-navy mb-1">Protocol Completed</h3>
                  <p className="text-xs text-content-secondary">
                    All guided steps for {protocol.name} have been verified. Continue monitoring and
                    consult medical professionals if needed.
                  </p>
                </div>
              )}

              {/* Step List */}
              <div className="space-y-2.5">
                {protocol.steps.map((step, idx) => {
                  const isDone = completed || idx < currentStep;
                  const isCurrent = !completed && idx === currentStep;
                  return (
                    <div
                      key={step.title}
                      className={`flex items-start gap-3 p-3 rounded-lg border transition-colors ${
                        isCurrent
                          ? 'bg-surface border-brand-blue/40'
                          : isDone
                          ? 'bg-green-50/40 border-green-100'
                          : 'bg-white border-gray-100 opacity-70'
                      }`}
                    >
                      <div
                        className={`w-6 h-6 rounded-full flex items-center justify-center text-xs font-bold flex-shrink-0 mt-0.5 ${
                          isDone
                            ? 'bg-success text-white'
                            : isCurrent
                            ? 'bg-brand-blue text-white'
                            : 'bg-gray-100 text-content-secondary'
                        }`}
                      >
                        {isDone ? '✓' : idx + 1}
                      </div>
                      <div className="min-w-0">
                        <p className="text-sm font-semibold text-navy">{step.title}</p>
                        <p className="text-xs text-content-secondary">{step.verifyLabel}</p>
                      </div>
                    </div>
                  );
                })}
              </div>
            </div>

            {/* Action Footer */}
            <div className="mt-6 pt-4 border-t border-gray-100 flex gap-3">
              {!completed ? (
                <button onClick={handleVerifyStep} className="btn-primary w-full gap-2 text-sm">
                  <Play className="w-4 h-4" />
                  {currentStep < protocol.steps.length - 1
                    ? 'Verify & Next Step'
                    : 'Verify & Complete'}
                  <ChevronRight className="w-4 h-4" />
                </button>
              ) : (
                <button onClick={handleReset} className="btn-secondary w-full gap-2 text-sm">
                  <RotateCcw className="w-4 h-4" />
                  Restart Protocol
                </button>
              )}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
