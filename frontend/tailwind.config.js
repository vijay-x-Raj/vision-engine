/** @type {import('tailwindcss').Config} */
module.exports = {
  content: ["./app/**/*.{js,jsx}", "./components/**/*.{js,jsx}"],
  theme: {
    extend: {
      colors: {
        ink: "#F3F6FB",
        panel: "#FFFFFF",
        border: "#E2E8F0",
        accent: "#5B6BFF",
        accentSoft: "#A7B2FF",
        warn: "#F59E0B",
        alert: "#EF4444",
        muted: "#667085",
        highlight: "#0B1220",
      },
      boxShadow: {
        soft: "0 16px 30px rgba(15, 23, 42, 0.08)",
        frame: "0 1px 0 rgba(226, 232, 240, 0.9), 0 16px 30px rgba(15, 23, 42, 0.08)",
      },
      fontFamily: {
        sans: ["Space Grotesk", "Sora", "Segoe UI", "sans-serif"],
        mono: ["JetBrains Mono", "Fira Code", "Consolas", "monospace"],
      },
    },
  },
  plugins: [],
};
