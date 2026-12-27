export default {
  darkMode: 'class',
  content: ['./index.html', './src/**/*.{ts,tsx}'],
  theme: { extend: {
    colors: {
      oracle: { DEFAULT: '#C74634', fonce: '#A3362A', clair: '#E4604D' }, anthracite: '#2A2623',
      g1: 'var(--g1)', g2: 'var(--g2)', g3: 'var(--g3)',
    },
    fontFamily: { sans: ['"Inter Variable"', '"Segoe UI"', 'system-ui', 'sans-serif'], mono: ['"Cascadia Mono"', 'Consolas', 'monospace'] },
    boxShadow: { carte: '0 1px 2px rgb(0 0 0 / .05), 0 4px 16px rgb(0 0 0 / .04)' },
  } },
  plugins: [],
}
