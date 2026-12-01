import { useState, useEffect } from 'react';
import { Sliders, Camera, Volume2, Server, CheckCircle, RotateCcw } from 'lucide-react';

const SETTINGS_KEY = 'vm_settings';

const defaultSettings = {
  cameraResolution: '720p',
  confidenceThreshold: 65,
  voiceGuidance: true,
  autoAdvance: true,
};

export default function Settings() {
  const [settings, setSettings] = useState(defaultSettings);
  const [saved, setSaved] = useState(false);

  useEffect(() => {
    try {
      const raw = localStorage.getItem(SETTINGS_KEY);
      if (raw) {
        setSettings((prev) => ({ ...prev, ...JSON.parse(raw) }));
      }
    } catch {
      // Ignore storage read errors
    }
  }, []);

  const updateSetting = (key, value) => {
    setSettings((prev) => ({ ...prev, [key]: value }));
    if (saved) setSaved(false);
  };

  const handleSave = (e) => {
    e.preventDefault();
    try {
      localStorage.setItem(SETTINGS_KEY, JSON.stringify(settings));
      setSaved(true);
    } catch {
      // Ignore storage write errors
    }
  };

  const handleResetDefaults = () => {
    setSettings(defaultSettings);
    try {
      localStorage.removeItem(SETTINGS_KEY);
    } catch {
      // Ignore storage errors
    }
    setSaved(false);
  };

  const apiBaseUrl = import.meta.env.VITE_API_URL || 'http://localhost:8000/api';

  return (
    <div className="max-w-4xl mx-auto space-y-6">
      <form onSubmit={handleSave} className="card space-y-6">
        <div className="flex items-center justify-between border-b border-gray-100 pb-4">
          <div className="flex items-center gap-2.5">
            <Sliders className="w-5 h-5 text-brand-blue" />
            <div>
              <h2 className="text-lg font-semibold text-navy">Assistance &amp; Vision Settings</h2>
              <p className="text-xs text-content-secondary">
                Configure camera quality, detection sensitivity, and protocol feedback.
              </p>
            </div>
          </div>
          {saved && (
            <span className="inline-flex items-center gap-1.5 text-xs font-medium text-success bg-green-50 px-3 py-1 rounded-full">
              <CheckCircle className="w-3.5 h-3.5" />
              Saved
            </span>
          )}
        </div>

        {/* Camera & Detection */}
        <div className="space-y-4">
          <div className="flex items-center gap-2 text-sm font-semibold text-navy">
            <Camera className="w-4 h-4 text-brand-blue" />
            <span>Camera &amp; Detection</span>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-5">
            <div>
              <label htmlFor="resolution" className="block text-sm font-medium text-navy mb-1.5">
                Preferred Camera Resolution
              </label>
              <select
                id="resolution"
                value={settings.cameraResolution}
                onChange={(e) => updateSetting('cameraResolution', e.target.value)}
                className="input-field"
              >
                <option value="480p">480p (Low Bandwidth)</option>
                <option value="720p">720p HD (Recommended)</option>
                <option value="1080p">1080p Full HD</option>
              </select>
            </div>

            <div>
              <div className="flex items-center justify-between mb-1.5">
                <label htmlFor="threshold" className="text-sm font-medium text-navy">
                  Detection Confidence Threshold
                </label>
                <span className="text-xs font-semibold text-brand-blue">
                  {settings.confidenceThreshold}%
                </span>
              </div>
              <input
                id="threshold"
                type="range"
                min="30"
                max="95"
                step="5"
                value={settings.confidenceThreshold}
                onChange={(e) => updateSetting('confidenceThreshold', Number(e.target.value))}
                className="w-full accent-brand-blue cursor-pointer mt-2"
              />
            </div>
          </div>
        </div>

        {/* Guidance Preferences */}
        <div className="space-y-3 pt-4 border-t border-gray-100">
          <div className="flex items-center gap-2 text-sm font-semibold text-navy">
            <Volume2 className="w-4 h-4 text-brand-teal" />
            <span>Guidance Preferences</span>
          </div>

          <label className="flex items-center justify-between p-3.5 rounded-xl bg-surface cursor-pointer">
            <div>
              <p className="text-sm font-medium text-navy">Voice Prompt Guidance</p>
              <p className="text-xs text-content-secondary">
                Read each verified step instruction aloud during active assistance.
              </p>
            </div>
            <input
              type="checkbox"
              checked={settings.voiceGuidance}
              onChange={(e) => updateSetting('voiceGuidance', e.target.checked)}
              className="w-4 h-4 rounded border-gray-300 text-brand-blue focus:ring-brand-blue"
            />
          </label>

          <label className="flex items-center justify-between p-3.5 rounded-xl bg-surface cursor-pointer">
            <div>
              <p className="text-sm font-medium text-navy">Auto-Advance Verified Steps</p>
              <p className="text-xs text-content-secondary">
                Automatically proceed once the action verifier confirms hand placement.
              </p>
            </div>
            <input
              type="checkbox"
              checked={settings.autoAdvance}
              onChange={(e) => updateSetting('autoAdvance', e.target.checked)}
              className="w-4 h-4 rounded border-gray-300 text-brand-blue focus:ring-brand-blue"
            />
          </label>
        </div>

        {/* Backend Endpoint Info */}
        <div className="space-y-2 pt-4 border-t border-gray-100">
          <div className="flex items-center gap-2 text-sm font-semibold text-navy">
            <Server className="w-4 h-4 text-navy" />
            <span>Backend API Configuration</span>
          </div>
          <div className="p-3.5 rounded-xl bg-surface flex flex-col sm:flex-row sm:items-center justify-between gap-2">
            <span className="text-xs text-content-secondary">Active VITE_API_URL</span>
            <code className="text-xs font-mono text-navy bg-white px-2.5 py-1 rounded border border-gray-200">
              {apiBaseUrl}
            </code>
          </div>
        </div>

        {/* Actions */}
        <div className="flex flex-wrap items-center justify-between gap-3 pt-2">
          <button
            type="button"
            onClick={handleResetDefaults}
            className="btn-outline text-sm gap-2"
          >
            <RotateCcw className="w-4 h-4" />
            Reset Defaults
          </button>
          <button type="submit" className="btn-primary text-sm">
            Save Settings
          </button>
        </div>
      </form>
    </div>
  );
}
