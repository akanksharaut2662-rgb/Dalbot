"use client";

import { useState, useMemo, createContext, useContext } from "react";
import { ThemeProvider } from "@mui/material/styles";
import CssBaseline from "@mui/material/CssBaseline";
import { buildTheme } from "@/theme/theme";

// Context so any component can read mode and call toggleTheme
export const ThemeModeContext = createContext({
  mode: "light",
  toggleTheme: () => {},
});

export function useThemeMode() {
  return useContext(ThemeModeContext);
}

export default function ThemeRegistry({ children }) {
  const [mode, setMode] = useState(() => {
    // Persist theme across page refreshes during same session
    if (typeof window !== "undefined") {
      return sessionStorage.getItem("themeMode") || "light";
    }
    return "light";
  });

  const toggleTheme = () => {
    setMode((prev) => {
      const next = prev === "light" ? "dark" : "light";
      if (typeof window !== "undefined") {
        sessionStorage.setItem("themeMode", next);
      }
      return next;
    });
  };

  const theme = useMemo(() => buildTheme(mode), [mode]);

  return (
    <ThemeModeContext.Provider value={{ mode, toggleTheme }}>
      <ThemeProvider theme={theme}>
        <CssBaseline />
        {children}
      </ThemeProvider>
    </ThemeModeContext.Provider>
  );
}
