import { useState, useEffect } from 'react';
import { User, Mail, Phone, HeartPulse, Save, CheckCircle } from 'lucide-react';

const STORAGE_KEY = 'vm_profile';

const defaultProfile = {
  name: 'Alex Morgan',
  email: 'alex.morgan@example.com',
  emergencyContactName: 'Jordan Morgan',
  emergencyContactPhone: '+1 (555) 014-8820',
  bloodType: 'O+',
  medicalNotes: 'No known drug allergies.',
};

export default function Profile() {
  const [profile, setProfile] = useState(defaultProfile);
  const [saved, setSaved] = useState(false);

  useEffect(() => {
    try {
      const raw = localStorage.getItem(STORAGE_KEY);
      if (raw) {
        setProfile((prev) => ({ ...prev, ...JSON.parse(raw) }));
      }
    } catch {
      // Ignore storage read errors
    }
  }, []);

  const handleChange = (field, value) => {
    setProfile((prev) => ({ ...prev, [field]: value }));
    if (saved) setSaved(false);
  };

  const handleSubmit = (e) => {
    e.preventDefault();
    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(profile));
      setSaved(true);
    } catch {
      // Ignore storage write errors
    }
  };

  return (
    <div className="max-w-4xl mx-auto space-y-6">
      {/* Summary Header */}
      <div className="card flex flex-col sm:flex-row sm:items-center gap-5">
        <div className="w-16 h-16 rounded-2xl bg-brand-blue text-white flex items-center justify-center flex-shrink-0">
          <User className="w-8 h-8" />
        </div>
        <div className="flex-1 min-w-0">
          <h2 className="text-xl font-bold text-navy truncate">{profile.name || 'User'}</h2>
          <p className="text-sm text-content-secondary truncate">{profile.email}</p>
          <span className="inline-block mt-2 px-2.5 py-0.5 rounded-full text-xs font-medium bg-blue-50 text-brand-blue">
            Local Prototype Profile
          </span>
        </div>
      </div>

      {/* Form */}
      <form onSubmit={handleSubmit} className="card space-y-6">
        <div className="flex items-center justify-between border-b border-gray-100 pb-4">
          <div>
            <h3 className="text-lg font-semibold text-navy">Personal &amp; Emergency Details</h3>
            <p className="text-xs text-content-secondary">
              Stored locally in your browser until backend authentication is connected.
            </p>
          </div>
          {saved && (
            <span className="inline-flex items-center gap-1.5 text-xs font-medium text-success bg-green-50 px-3 py-1 rounded-full">
              <CheckCircle className="w-3.5 h-3.5" />
              Saved
            </span>
          )}
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 gap-5">
          <div>
            <label htmlFor="profile-name" className="block text-sm font-medium text-navy mb-1.5">
              Full Name
            </label>
            <div className="relative">
              <User className="absolute left-3.5 top-1/2 -translate-y-1/2 w-4 h-4 text-content-secondary" />
              <input
                id="profile-name"
                type="text"
                value={profile.name}
                onChange={(e) => handleChange('name', e.target.value)}
                className="input-field pl-10"
              />
            </div>
          </div>

          <div>
            <label htmlFor="profile-email" className="block text-sm font-medium text-navy mb-1.5">
              Email Address
            </label>
            <div className="relative">
              <Mail className="absolute left-3.5 top-1/2 -translate-y-1/2 w-4 h-4 text-content-secondary" />
              <input
                id="profile-email"
                type="email"
                value={profile.email}
                onChange={(e) => handleChange('email', e.target.value)}
                className="input-field pl-10"
              />
            </div>
          </div>

          <div>
            <label htmlFor="ec-name" className="block text-sm font-medium text-navy mb-1.5">
              Emergency Contact Name
            </label>
            <input
              id="ec-name"
              type="text"
              value={profile.emergencyContactName}
              onChange={(e) => handleChange('emergencyContactName', e.target.value)}
              className="input-field"
            />
          </div>

          <div>
            <label htmlFor="ec-phone" className="block text-sm font-medium text-navy mb-1.5">
              Emergency Contact Phone
            </label>
            <div className="relative">
              <Phone className="absolute left-3.5 top-1/2 -translate-y-1/2 w-4 h-4 text-content-secondary" />
              <input
                id="ec-phone"
                type="tel"
                value={profile.emergencyContactPhone}
                onChange={(e) => handleChange('emergencyContactPhone', e.target.value)}
                className="input-field pl-10"
              />
            </div>
          </div>

          <div>
            <label htmlFor="blood-type" className="block text-sm font-medium text-navy mb-1.5">
              Blood Type
            </label>
            <div className="relative">
              <HeartPulse className="absolute left-3.5 top-1/2 -translate-y-1/2 w-4 h-4 text-content-secondary" />
              <select
                id="blood-type"
                value={profile.bloodType}
                onChange={(e) => handleChange('bloodType', e.target.value)}
                className="input-field pl-10"
              >
                {['A+', 'A-', 'B+', 'B-', 'AB+', 'AB-', 'O+', 'O-', 'Unknown'].map((type) => (
                  <option key={type} value={type}>
                    {type}
                  </option>
                ))}
              </select>
            </div>
          </div>

          <div className="sm:col-span-2">
            <label htmlFor="medical-notes" className="block text-sm font-medium text-navy mb-1.5">
              Allergies &amp; Medical Notes
            </label>
            <textarea
              id="medical-notes"
              rows={3}
              value={profile.medicalNotes}
              onChange={(e) => handleChange('medicalNotes', e.target.value)}
              className="input-field"
            />
          </div>
        </div>

        <div className="flex justify-end pt-2">
          <button type="submit" className="btn-primary gap-2 text-sm">
            <Save className="w-4 h-4" />
            Save Profile
          </button>
        </div>
      </form>
    </div>
  );
}
