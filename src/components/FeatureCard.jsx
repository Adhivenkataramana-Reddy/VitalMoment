export default function FeatureCard({
  icon: Icon,
  title,
  description,
  accent = 'blue',
  badge,
  className = '',
}) {
  const accentMap = {
    blue: 'bg-blue-50 text-brand-blue',
    teal: 'bg-teal-50 text-brand-teal',
    navy: 'bg-navy-50 text-navy',
    green: 'bg-green-50 text-success',
    amber: 'bg-amber-50 text-warning',
    red: 'bg-red-50 text-danger',
  };

  return (
    <div
      className={`card h-full flex flex-col group hover:shadow-md hover:border-gray-200 transition-all duration-200 ${className}`}
    >
      <div className="flex items-start justify-between gap-3 mb-4">
        <div
          className={`w-12 h-12 rounded-xl flex items-center justify-center flex-shrink-0 ${
            accentMap[accent] || accentMap.blue
          }`}
        >
          {Icon && <Icon className="w-6 h-6" />}
        </div>
        {badge !== undefined && badge !== null && (
          <span className="w-7 h-7 bg-brand-blue text-white rounded-full flex items-center justify-center text-xs font-bold shadow-sm flex-shrink-0">
            {badge}
          </span>
        )}
      </div>
      <h3 className="text-base xl:text-lg font-semibold text-navy mb-2">{title}</h3>
      <p className="text-sm text-content-secondary leading-relaxed">{description}</p>
    </div>
  );
}
