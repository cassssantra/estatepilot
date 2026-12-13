/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{ts,tsx}'],
  theme: {
    extend: {
      colors: {
        midnight: '#07111F',
        deep: '#0B1728',
        slate: { DEFAULT: '#17283D', 600: '#22374F' },
        electric: '#438BFF',
        cyan: { soft: '#70D7F2' },
        warm: '#F7F8FA',
        muted: '#9AA9BA',
        gold: '#C6A66B',
      },
      fontFamily: { sans: ['Manrope', 'Inter', 'system-ui', 'sans-serif'] },
    },
  },
  plugins: [],
};
