/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,ts,jsx,tsx}"],
  theme: {
    extend: {
      colors: {
        navy: {
          50: "#E0F2FE",
          100: "#BAE6FD",
          200: "#7DD3FC",
          600: "#0E7490",
          700: "#083358",
          800: "#062544",
          900: "#041830",
          950: "#020B1C",
        },
        academic: {
          50: "rgba(34, 211, 238, 0.12)",
          100: "rgba(34, 211, 238, 0.22)",
          200: "rgba(56, 189, 248, 0.35)",
          500: "#22D3EE",
          600: "#06B6D4",
          700: "#0891B2",
        },
        bio: {
          400: "#2DD4BF",
          500: "#14B8A6",
          600: "#0D9488",
        },
      },
      fontFamily: {
        sans: ['"Plus Jakarta Sans"', "Inter", "system-ui", "sans-serif"],
        serif: ['"Source Serif 4"', "Georgia", "serif"],
        mono: ['"JetBrains Mono"', "ui-monospace", "monospace"],
      },
      boxShadow: {
        card: "0 4px 24px rgba(0, 8, 22, 0.42), inset 0 1px 0 rgba(103, 232, 249, 0.12)",
        elevated: "0 12px 40px rgba(0, 8, 22, 0.62), 0 0 28px rgba(34, 211, 238, 0.16), inset 0 1px 0 rgba(103, 232, 249, 0.24)",
        glow: "0 0 18px rgba(34, 211, 238, 0.42), 0 0 38px rgba(45, 212, 191, 0.2)",
        "glow-sm": "0 0 12px rgba(34, 211, 238, 0.35)",
      },
    },
  },
  plugins: [],
};
