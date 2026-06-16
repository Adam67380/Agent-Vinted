/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,ts,jsx,tsx}'],
  theme: {
    extend: {
      colors: {
        background: '#0F1117',
        surface: '#1C1F2E',
        'surface-2': '#252840',
        accent: '#6366F1',
        'accent-hover': '#4F52D3',
        success: '#22C55E',
        danger: '#EF4444',
        warning: '#F59E0B',
        muted: '#64748B',
      },
      fontFamily: {
        sans: ['Inter', 'system-ui', 'sans-serif'],
        mono: ['JetBrains Mono', 'Fira Code', 'monospace'],
      },
    },
  },
  plugins: [],
};
