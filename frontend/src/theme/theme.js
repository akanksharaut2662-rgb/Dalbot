import { createTheme } from "@mui/material/styles";

export function buildTheme(mode) {
  return createTheme({
    palette: {
      mode,
      primary: {
        main: "#1976d2",
      },
      secondary: {
        main: "#2e7d32",
      },
      background: mode === "light"
        ? { default: "#f5f5f5", paper: "#ffffff" }
        : { default: "#121212", paper: "#1e1e1e" },
    },
    shape: { borderRadius: 8 },
    spacing: 8,
    typography: {
      fontFamily: "var(--font-geist-sans), system-ui, sans-serif",
    },
  });
}