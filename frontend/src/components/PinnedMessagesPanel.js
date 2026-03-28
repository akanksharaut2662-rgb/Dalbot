"use client";

import React from "react";
import Paper from "@mui/material/Paper";
import Box from "@mui/material/Box";
import Typography from "@mui/material/Typography";
import IconButton from "@mui/material/IconButton";
import Button from "@mui/material/Button";
import List from "@mui/material/List";
import ListItem from "@mui/material/ListItem";
import Chip from "@mui/material/Chip";
import Alert from "@mui/material/Alert";
import Dialog from "@mui/material/Dialog";
import DialogTitle from "@mui/material/DialogTitle";
import DialogContent from "@mui/material/DialogContent";
import DialogActions from "@mui/material/DialogActions";
import CloseIcon from "@mui/icons-material/Close";
import PushPinIcon from "@mui/icons-material/PushPin";
import ClearAllIcon from "@mui/icons-material/ClearAll";
import { css } from "@emotion/react";

const pinnedPanelStyles = css`
  background: linear-gradient(135deg, #fef5e7 0%, #fff9e6 100%);
  border: 2px solid #f39c12;
  border-radius: 8px;
  padding: 12px;
  margin-bottom: 16px;
  box-shadow: 0 2px 8px rgba(243, 156, 18, 0.15);
  position: sticky;
  top: 0;
  z-index: 1000;

  &:hover {
    box-shadow: 0 4px 12px rgba(243, 156, 18, 0.25);
  }
`;

const pinnedMessageItemStyles = css`
  background-color: #fffaf0;
  border-left: 4px solid #f39c12;
  margin-bottom: 8px;
  padding: 8px;
  border-radius: 4px;
  display: flex;
  align-items: flex-start;
  gap: 8px;
  transition: all 0.2s ease-in-out;

  &:hover {
    background-color: #fff8e7;
    box-shadow: 0 2px 6px rgba(243, 156, 18, 0.2);
  }
`;

const emptyStateStyles = css`
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 24px;
  text-align: center;
  color: #7f8c8d;
`;

export default function PinnedMessagesPanel({
  pinnedMessages = [],
  onUnpin = () => {},
  onClearAll = () => {},
  maxMessageLength = 150,
  compact = false,
  maxHeight = "300px",
}) {
  const [openClearDialog, setOpenClearDialog] = React.useState(false);

  if (!pinnedMessages || pinnedMessages.length === 0) {
    return null;
  }

  const handleClearAllClick = () => {
    setOpenClearDialog(true);
  };

  const handleClearConfirm = () => {
    setOpenClearDialog(false);
    onClearAll();
  };

  const handleClearCancel = () => {
    setOpenClearDialog(false);
  };

  const truncateText = (text, maxLength) => {
    if (!text) return "";
    if (text.length > maxLength) {
      return text.substring(0, maxLength) + "...";
    }
    return text;
  };

  const getRoleColor = (role) => {
    return role === "user" ? "#3498db" : "#27ae60";
  };

  const getRoleLabel = (role) => {
    return role === "user" ? "You" : "Assistant";
  };

  return (
    <>
      <Paper
        css={pinnedPanelStyles}
        data-testid="pinned-messages-panel"
        role="region"
        aria-label="Pinned messages section"
        elevation={2}
      >
        <Box
          sx={{
            display: "flex",
            justifyContent: "space-between",
            alignItems: "center",
            marginBottom: 1,
          }}
        >
          <Box sx={{ display: "flex", alignItems: "center", gap: 1 }}>
            <PushPinIcon sx={{ color: "#f39c12", fontSize: "1.2rem" }} />
            <Typography
              variant="subtitle2"
              sx={{
                fontWeight: 600,
                color: "#d68910",
              }}
            >
              Pinned Messages ({pinnedMessages.length})
            </Typography>
          </Box>
          {pinnedMessages.length > 0 && (
            <IconButton
              size="small"
              onClick={handleClearAllClick}
              data-testid="clear-all-button"
              title="Clear all pinned messages"
              aria-label="Clear all pinned messages"
              sx={{
                color: "#e74c3c",
                "&:hover": {
                  backgroundColor: "#fadbd8",
                },
              }}
            >
              <ClearAllIcon fontSize="small" />
            </IconButton>
          )}
        </Box>

        <Box
          data-testid="pinned-messages-scroll-container"
          sx={{
            maxHeight: maxHeight,
            overflowY: "auto",
            paddingRight: "4px",
            "&::-webkit-scrollbar": {
              width: "6px",
            },
            "&::-webkit-scrollbar-track": {
              backgroundColor: "#f5f5f5",
            },
            "&::-webkit-scrollbar-thumb": {
              backgroundColor: "#d5d5d5",
              borderRadius: "3px",
              "&:hover": {
                backgroundColor: "#a8a8a8",
              },
            },
          }}
        >
          <List
            sx={{
              padding: 0,
              margin: 0,
            }}
          >
            {pinnedMessages.map((message, index) => (
              <ListItem
                key={`${message.id}-${index}`}
                disableGutters
                css={pinnedMessageItemStyles}
                data-testid="pinned-message-item"
                sx={{
                  ...(compact && {
                    padding: "4px 6px",
                  }),
                }}
              >
                <Box
                  sx={{
                    display: "flex",
                    alignItems: "flex-start",
                    gap: 1,
                    flex: 1,
                    minWidth: 0,
                  }}
                >
                  <PushPinIcon
                    data-testid="pin-icon"
                    sx={{
                      fontSize: "1rem",
                      color: "#f39c12",
                      marginTop: "2px",
                      flexShrink: 0,
                    }}
                  />

                  <Box sx={{ flex: 1, minWidth: 0 }}>
                    <Box sx={{ display: "flex", alignItems: "center", gap: 1, mb: 0.5 }}>
                      <Chip
                        data-testid="role-badge"
                        label={getRoleLabel(message.role)}
                        size="small"
                        sx={{
                          backgroundColor: getRoleColor(message.role),
                          color: "white",
                          height: "20px",
                          fontSize: "0.7rem",
                          fontWeight: 600,
                          flexShrink: 0,
                        }}
                      />
                    </Box>
                    <Typography
                      variant="body2"
                      sx={{
                        color: "#2c3e50",
                        wordBreak: "break-word",
                        overflow: "hidden",
                        textOverflow: "ellipsis",
                        display: "-webkit-box",
                        WebkitLineClamp: compact ? 1 : 2,
                        WebkitBoxOrient: "vertical",
                      }}
                    >
                      {truncateText(message.text, maxMessageLength)}
                    </Typography>
                  </Box>
                </Box>

                <IconButton
                  size="small"
                  onClick={() => onUnpin(message.id)}
                  data-testid="unpin-button"
                  title={`Unpin message from ${getRoleLabel(message.role)}`}
                  aria-label={`Unpin message: ${message.text.substring(0, 30)}...`}
                  sx={{
                    color: "#e74c3c",
                    marginLeft: "auto",
                    flexShrink: 0,
                    "&:hover": {
                      backgroundColor: "#fadbd8",
                    },
                  }}
                >
                  <CloseIcon fontSize="small" />
                </IconButton>
              </ListItem>
            ))}
          </List>
        </Box>
      </Paper>

      {/* Clear All Confirmation Dialog */}
      <Dialog
        open={openClearDialog}
        onClose={handleClearCancel}
        data-testid="confirm-clear-dialog"
      >
        <DialogTitle>Clear All Pinned Messages?</DialogTitle>
        <DialogContent>
          <Typography>
            Are you sure you want to clear all {pinnedMessages.length} pinned messages?
            This action cannot be undone.
          </Typography>
        </DialogContent>
        <DialogActions>
          <Button onClick={handleClearCancel}>Cancel</Button>
          <Button
            onClick={handleClearConfirm}
            variant="contained"
            color="error"
            autoFocus
            startIcon={<ClearAllIcon />}
          >
            Clear All
          </Button>
        </DialogActions>
      </Dialog>
    </>
  );
}
