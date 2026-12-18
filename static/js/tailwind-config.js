tailwind.config = {
  theme: {
    extend: {
      colors: {
        obsidian: "#0B0B0C", surface: "#101011", panel: "#171717", composer: "#212124",
        edge: "#2C2C2E", ink: "#F5F5F5", muted: "#A1A1AA", faint: "#71717A",
        emerald: "#00F5A0", cyan: "#38BDF8", accent: "#3B82F6", accent2: "#00D2FF",
      },
      fontFamily: {
        sans: ["Inter", "ui-sans-serif", "system-ui", "sans-serif"],
        mono: ['"JetBrains Mono"', "ui-monospace", "SFMono-Regular", "Menlo", "monospace"],
      },
      boxShadow: {
        "focus-ring": "0 0 0 3px rgba(59,130,246,0.18)",
        composer: "0 8px 32px rgba(0,0,0,0.45)",
        "send-glow": "0 0 16px rgba(59,130,246,0.45)",
      },
    },
  },
};
