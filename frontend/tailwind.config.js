/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  darkMode: 'class',
  theme: {
    extend: {
      colors: {
        navy: {
          950: '#070b14',
          900: '#0b1120',
          850: '#0f172a',
          800: '#17223b',
          700: '#1e2e4f',
          600: '#2a3f6d',
        },
        charcoal: {
          950: '#090a0f',
          900: '#12141c',
          850: '#181b26',
          800: '#222634',
          700: '#2f3548',
        },
        hazard: {
          amber: '#f59e0b',
          red: '#ef4444',
          cyan: '#06b6d4',
          emerald: '#10b981',
        }
      },
      fontFamily: {
        mono: ['JetBrains Mono', 'Consolas', 'monospace'],
        sans: ['Inter', 'system-ui', 'sans-serif'],
      }
    },
  },
  plugins: [],
}
