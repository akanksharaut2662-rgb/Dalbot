"use client";

import { useState, useEffect } from "react";
import Box from "@mui/material/Box";
import Typography from "@mui/material/Typography";
import TextField from "@mui/material/TextField";
import Button from "@mui/material/Button";
import Snackbar from "@mui/material/Snackbar";
import RefreshIcon from "@mui/icons-material/Refresh";
import LockIcon from "@mui/icons-material/Lock";

export default function AdminPage() {
  const [passphrase, setPassphrase] = useState("");
  const [authenticated, setAuthenticated] = useState(false);
  const [refreshLoading, setRefreshLoading] = useState(false);
  const [lastUpdated, setLastUpdated] = useState(null);
  const [nextScheduled, setNextScheduled] = useState(null);
  const [snack, setSnack] = useState({ open: false, message: "" });

  useEffect(() => {
    const stored = sessionStorage.getItem("adminKey");
    if (stored) {
      setPassphrase(stored);
      setAuthenticated(true);
    }
  }, []);

  useEffect(() => {
    fetch("/api/dal-info")
      .then((res) => res.ok && res.json())
      .then((data) => {
        if (data) {
          setLastUpdated(data.last_updated ?? null);
          setNextScheduled(data.next_scheduled ?? null);
        }
      })
      .catch(() => { });
  }, []);

  const handleLogin = (e) => {
    e.preventDefault();
    if (!passphrase.trim()) return;
    sessionStorage.setItem("adminKey", passphrase.trim());
    setAuthenticated(true);
  };

  const handleLogout = () => {
    sessionStorage.removeItem("adminKey");
    setPassphrase("");
    setAuthenticated(false);
  };

  const handleRefreshClick = async () => {
    if (refreshLoading) return;
    setRefreshLoading(true);
    setSnack({ open: true, message: "Scraping started..." });

    const key = sessionStorage.getItem("adminKey") || "";

    try {
      const res = await fetch("/api/dal-info", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          "X-Admin-Key": key,
        },
        body: JSON.stringify({
          scope: "all",
          max_pages: 1000,
          incremental: true,
          download_files: true,
        }),
      });

      if (res.status === 403) {
        setSnack({ open: true, message: "Invalid passphrase. Access denied." });
        setRefreshLoading(false);
        return;
      }

      if (!res.ok) {
        setSnack({ open: true, message: "Failed to start scraping." });
        setRefreshLoading(false);
        return;
      }

      const job = await res.json();
      const jobId = job.job_id;
      setSnack({ open: true, message: "Scraping in progress..." });

      const interval = setInterval(async () => {
        try {
          const statusRes = await fetch(`/api/dal-info?jobId=${jobId}`);
          const status = await statusRes.json();

          if (status.status === "completed") {
            clearInterval(interval);
            setRefreshLoading(false);
            setSnack({
              open: true,
              message: `Done! ${status.pages_scraped} pages and ${status.files_processed} files updated.`,
            });
          } else if (status.status === "failed") {
            clearInterval(interval);
            setRefreshLoading(false);
            setSnack({ open: true, message: "Scraping failed. Check server logs." });
          }
        } catch {
          clearInterval(interval);
          setRefreshLoading(false);
          setSnack({ open: true, message: "Error checking scrape status." });
        }
      }, 5000);
    } catch {
      setSnack({ open: true, message: "Could not connect to scraper." });
      setRefreshLoading(false);
    }
  };

  if (!authenticated) {
    return (
      <Box
        sx={{
          minHeight: "100vh",
          display: "flex",
          alignItems: "center",
          justifyContent: "center",
          bgcolor: "background.default",
        }}
      >
        <Box
          component="form"
          onSubmit={handleLogin}
          sx={{
            p: 4,
            borderRadius: 2,
            bgcolor: "background.paper",
            boxShadow: 3,
            maxWidth: 400,
            width: "100%",
            display: "flex",
            flexDirection: "column",
            gap: 2,
          }}
        >
          <Box sx={{ display: "flex", alignItems: "center", gap: 1, mb: 1 }}>
            <LockIcon color="primary" />
            <Typography variant="h6" fontWeight={600}>
              Admin Access
            </Typography>
          </Box>
          <Typography variant="body2" color="text.secondary">
            Enter the admin passphrase to manage data refresh.
          </Typography>
          <TextField
            fullWidth
            size="small"
            type="password"
            label="Passphrase"
            value={passphrase}
            onChange={(e) => setPassphrase(e.target.value)}
            autoFocus
          />
          <Button type="submit" variant="contained" fullWidth>
            Unlock
          </Button>
        </Box>
      </Box>
    );
  }

  return (
    <Box
      sx={{
        minHeight: "100vh",
        display: "flex",
        alignItems: "center",
        justifyContent: "center",
        bgcolor: "background.default",
      }}
    >
      <Box
        sx={{
          p: 4,
          borderRadius: 2,
          bgcolor: "background.paper",
          boxShadow: 3,
          maxWidth: 480,
          width: "100%",
          display: "flex",
          flexDirection: "column",
          gap: 2,
        }}
      >
        <Box sx={{ display: "flex", alignItems: "center", justifyContent: "space-between" }}>
          <Typography variant="h6" fontWeight={600}>
            Data Refresh Admin
          </Typography>
          <Button size="small" variant="text" onClick={handleLogout}>
            Lock
          </Button>
        </Box>

        <Box sx={{ display: "flex", flexDirection: "column", gap: 0.5 }}>
          <Typography variant="body2" color="text.secondary">
            Last updated: {lastUpdated ? new Date(lastUpdated).toLocaleString() : "N/A"}
          </Typography>
          <Typography variant="body2" color="text.secondary">
            Next update: {nextScheduled ? new Date(nextScheduled).toLocaleString() : "N/A"}
          </Typography>
        </Box>

        <Button
          variant="contained"
          startIcon={
            <RefreshIcon
              sx={{
                animation: refreshLoading ? "spin 1s linear infinite" : "none",
                "@keyframes spin": {
                  "0%": { transform: "rotate(0deg)" },
                  "100%": { transform: "rotate(360deg)" },
                },
              }}
            />
          }
          onClick={handleRefreshClick}
          disabled={refreshLoading}
          fullWidth
        >
          {refreshLoading ? "Refreshing..." : "Refresh website data"}
        </Button>
      </Box>

      <Snackbar
        open={snack.open}
        autoHideDuration={4000}
        onClose={() => setSnack((s) => ({ ...s, open: false }))}
        message={snack.message}
        anchorOrigin={{ vertical: "bottom", horizontal: "center" }}
      />
    </Box>
  );
}
