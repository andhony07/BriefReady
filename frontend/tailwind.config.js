/** @type {import('tailwindcss').Config} */
export default {
  darkMode: 'class',
  content: ['./index.html', './src/**/*.{js,ts,jsx,tsx}'],
  theme: {
    extend: {
      colors: {
        navy: '#10152B',
        deepIndigo: '#29265F',
        indigoPrimary: '#6557F5',
        softViolet: '#A78BFA',
        mint: '#48D6AE',
        surfaceBg: '#F7F8FC',
        inkMain: '#20243A',
        inkMuted: '#747B91',
        borderLine: '#E7E9F1',
      },
      fontFamily: {
        sans: ['"Plus Jakarta Sans"', '"Inter"', 'system-ui', '-apple-system', 'sans-serif'],
      },
      boxShadow: {
        card: '0 2px 10px -2px rgba(16, 21, 43, 0.05), 0 1px 3px rgba(16, 21, 43, 0.03)',
        soft: '0 10px 30px -10px rgba(41, 38, 95, 0.14)',
        glow: '0 8px 24px -6px rgba(101, 87, 245, 0.35)',
      },
    },
  },
  plugins: [],
};
