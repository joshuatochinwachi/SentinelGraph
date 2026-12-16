import type { Config } from "tailwindcss";

const config: Config = {
  content: ["./src/**/*.{js,ts,jsx,tsx,mdx}"],
  theme: {
    extend: {
      colors: {
        sg: {
          bg: "var(--sg-bg)",
          surface1: "var(--sg-surface-1)",
          surface2: "var(--sg-surface-2)",
          border: "var(--sg-border)",
          text: "var(--sg-text)",
          muted: "var(--sg-text-muted)",
          accent: "var(--sg-accent)",
          accentStrong: "var(--sg-accent-strong)",
          observed: "var(--sg-observed)",
          inferred: "var(--sg-inferred)",
          pass: "var(--sg-pass)",
          warn: "var(--sg-warn)",
          fail: "var(--sg-fail)",
        },
      },
      fontFamily: {
        sans: ["var(--sg-font-sans)"],
        mono: ["var(--sg-font-mono)"],
      },
    },
  },
  plugins: [],
};

export default config;
