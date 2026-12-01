import { forwardRef } from 'react';

const variants = {
  primary: 'btn-primary',
  secondary: 'btn-secondary',
  outline: 'btn-outline',
  teal: 'btn-teal',
  ghost: 'px-4 py-2 text-content-secondary hover:text-navy hover:bg-gray-50 rounded-lg transition-colors font-medium',
  danger: 'inline-flex items-center justify-center px-6 py-3 bg-danger text-white font-semibold rounded-lg hover:bg-red-700 transition-colors',
};

const sizes = {
  sm: 'text-sm px-4 py-2',
  md: '',
  lg: 'text-lg px-8 py-4',
};

const Button = forwardRef(function Button(
  { variant = 'primary', size = 'md', className = '', children, ...props },
  ref
) {
  return (
    <button
      ref={ref}
      className={`${variants[variant]} ${sizes[size]} ${className}`}
      {...props}
    >
      {children}
    </button>
  );
});

export default Button;
