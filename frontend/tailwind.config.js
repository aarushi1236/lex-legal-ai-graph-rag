/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,ts,jsx,tsx}'],
  theme: {
    extend: {
      fontFamily: {
        display: ['"Playfair Display"', 'Georgia', 'serif'],
        body: ['"IBM Plex Sans"', 'system-ui', 'sans-serif'],
        mono: ['"IBM Plex Mono"', 'monospace'],
      },
      colors: {
        ink: {
          50:  '#f0f0ee',
          100: '#d9d9d5',
          200: '#b3b3ab',
          300: '#8c8c81',
          400: '#666659',
          500: '#404033',
          600: '#33332a',
          700: '#262620',
          800: '#1a1a16',
          900: '#0d0d0b',
        },
        gold: {
          300: '#f5d98a',
          400: '#f0c842',
          500: '#d4a820',
          600: '#b08a12',
        },
        legal: {
          red:   '#8b1a1a',
          blue:  '#1a3a5c',
          green: '#1a4a2e',
        }
      },
    },
  },
  plugins: [],
}
