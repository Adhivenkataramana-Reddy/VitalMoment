/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,jsx}'],
  theme: {
    extend: {
      colors: {
        navy: {
          DEFAULT: '#142D4E',
          50: '#E8EDF3',
          100: '#D1DBE7',
          200: '#A3B7CF',
          300: '#7593B7',
          400: '#476F9F',
          500: '#142D4E',
          600: '#10243E',
          700: '#0C1B2F',
          800: '#08121F',
          900: '#040910',
        },
        brand: {
          blue: '#2563EB',
          teal: '#14B8A6',
        },
        surface: {
          DEFAULT: '#F5F8FC',
          white: '#FFFFFF',
        },
        content: {
          primary: '#172B4D',
          secondary: '#64748B',
        },
        success: '#16A34A',
        warning: '#F59E0B',
        danger: '#DC2626',
      },
      fontFamily: {
        sans: ['Inter', 'system-ui', '-apple-system', 'sans-serif'],
      },
    },
  },
  plugins: [],
};
