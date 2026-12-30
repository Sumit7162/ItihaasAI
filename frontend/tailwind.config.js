/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,jsx}'],
  theme: {
    extend: {
      colors: {
        ink: '#14110f',
        deep: '#0f0d0b',
        panel: '#1f1a17',
        raised: '#2c2420',
        line: '#3a302a',
        paper: '#f4ebdf',
        muted: '#a99c8f',
        saffron: '#f0a13c',
        brick: '#d9614c',
        leaf: '#7fae74',
      },
      fontFamily: {
        display: ['"Yatra One"', 'Georgia', 'serif'],
        sans: ['"Mukta"', 'system-ui', 'sans-serif'],
      },
    },
  },
  plugins: [],
}
