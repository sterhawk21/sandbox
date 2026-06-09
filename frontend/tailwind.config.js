/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      fontFamily: {
        mono: ["ui-monospace", "SFMono-Regular", "Menlo", "Consolas", "monospace"],
      },
      colors: {
        // info-dense dark workbench palette
        panel: "#11161d",
        panelalt: "#0c1015",
        edge: "#1f2731",
        accent: "#3aa0ff",
      },
    },
  },
  plugins: [],
};
