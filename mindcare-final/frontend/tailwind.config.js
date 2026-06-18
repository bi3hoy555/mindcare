/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html','./src/**/*.{ts,tsx}'],
  theme: {
    extend: {
      fontFamily: { cairo: ['Cairo','sans-serif'] },
      colors: {
        purple: { 950:'#10002B' },
      },
    },
  },
  plugins: [],
}
