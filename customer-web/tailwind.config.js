/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{ts,tsx}'],
  theme: {
    extend: {
      colors: {
        midnight: '#10110f',
        deep: '#191b18',
        slate: { DEFAULT: '#282a26' },
        electric: '#9d763e',
        cyan: { soft: '#a3cdb9' },
        warm: '#f6f3eb',
        muted: '#acafa5',
        gold: '#d9b981',
      },
      fontFamily: {
        sans: ['Manrope', 'Inter', 'ui-sans-serif', 'system-ui', 'sans-serif'],
      },
      boxShadow: { lift: '0 24px 60px -24px rgba(0,0,0,0.6)' },
    },
  },
  plugins: [],
};
