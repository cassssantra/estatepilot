/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{ts,tsx}'],
  theme: {
    extend: {
      colors: {
        midnight: '#07111F',
        deep: '#0B1728',
        slate: { DEFAULT: '#17283D' },
        electric: '#438BFF',
        cyan: { soft: '#70D7F2' },
        warm: '#F7F8FA',
        muted: '#9AA9BA',
        gold: '#C6A66B',
      },
      fontFamily: {
        sans: ['Manrope', 'Inter', 'ui-sans-serif', 'system-ui', 'sans-serif'],
      },
      boxShadow: {
        lift: '0 24px 60px -24px rgba(0,0,0,0.6)',
      },
    },
  },
  plugins: [],
};
