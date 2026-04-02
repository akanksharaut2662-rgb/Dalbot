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
import Dialog from "@mui/material/Dialog";
import DialogTitle from "@mui/material/DialogTitle";
import DialogContent from "@mui/material/DialogContent";
import DialogActions from "@mui/material/DialogActions";
import CloseIcon from "@mui/icons-material/Close";
import PushPinIcon from "@mui/icons-material/PushPin";
import ClearAllIcon from "@mui/icons-material/ClearAll";
import ExpandLessIcon from "@mui/icons-material/ExpandLess";
import ExpandMoreIcon from "@mui/icons-material/ExpandMore";
import { css } from "@emotion/react";

const pinnedPanelStyles = css`
  background: #ffffff;
  border: 1px solid #e2e8f0;
  border-radius: 14px;
  padding: 24px 18px 12px;
  margin-bottom: 16px;
  box-shadow: 0 8px 24px rgba(15, 23, 42, 0.08);
  position: sticky;
  top: 0;
  z-index: 5;

  &:hover {
    box-shadow: 0 12px 28px rgba(15, 23, 42, 0.12);
  }
`;

const pinnedMessageItemStyles = css`
  background: #f8fafc;
  border: 1px solid #e2e8f0;
  margin-bottom: 12px;
  padding: 14px;
  border-radius: 10px;
  display: flex;
  align-items: flex-start;
  gap: 12px;
  transition: border-color 0.2s ease, box-shadow 0.2s ease, transform 0.2s ease;

  &:hover {
    border-color: #cbd5e1;
    box-shadow: 0 6px 14px rgba(15, 23, 42, 0.08);
    transform: translateY(-1px);
  }
`;

export default function PinnedMessagesPanel({
  pinnedMessages = [],
  onUnpin = () => { },
  onClearAll = () => { },
  onMessageClick = () => { },
  maxMessageLength = 150,
  compact = false,
  maxHeight = "300px",
}) {
  const [openClearDialog, setOpenClearDialog] = React.useState(false);
  const [isExpanded, setIsExpanded] = React.useState(true);

  if (!pinnedMessages || pinnedMessages.length === 0) {
    return (
      <Paper
        data-testid="pinned-messages-panel"
        className="pinned-panel-container"
      >
        <div data-testid="empty-pinned-state">
          No pinned messages
        </div>
      </Paper>
    );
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

  const toggleExpanded = () => {
    setIsExpanded((prev) => !prev);
  };

  const truncateText = (text, maxLength) => {
    if (!text) return "";
    if (text.length > maxLength) {
      return text.substring(0, maxLength) + "...";
    }
    return text;
  };

  const getQuestionPreview = (message) => {
    if (!message?.relatedQuestion) return "";
    return truncateText(message.relatedQuestion, Math.min(maxMessageLength, 120));
  };

  return (
    <>
      <Paper
        css={pinnedPanelStyles}
        className={`pinned-panel-container ${compact ? "compact-panel" : ""}`}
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
            px: 1,
            marginBottom: 1.25,
            pb: 1,
            borderBottom: "1px solid #e2e8f0",
          }}
        >
          <Box sx={{ display: "flex", alignItems: "center", gap: 1 }}>
            <Typography
              variant="subtitle2"
              sx={{
                fontWeight: 600,
                color: "#0f172a",
                letterSpacing: "0.01em",
              }}
            >
              Pinned Messages
            </Typography>
            <Chip
              label={pinnedMessages.length}
              size="small"
              sx={{
                height: 20,
                fontSize: "0.7rem",
                fontWeight: 700,
                bgcolor: "#fff7ed",
                color: "#9a3412",
                border: "1px solid #fdba74",
              }}
            />
          </Box>
          <Box sx={{ display: "flex", alignItems: "center", gap: 0.5 }}>
            <IconButton
              size="small"
              onClick={toggleExpanded}
              data-testid="toggle-pinned-messages-button"
              title={isExpanded ? "Hide pinned messages" : "Show pinned messages"}
              aria-label={isExpanded ? "Hide pinned messages" : "Show pinned messages"}
              aria-expanded={isExpanded}
              sx={{
                color: "#475569",
                "&:hover": {
                  backgroundColor: "#e2e8f0",
                  color: "#1e293b",
                },
              }}
            >
              {isExpanded ? <ExpandLessIcon fontSize="small" /> : <ExpandMoreIcon fontSize="small" />}
            </IconButton>
            {pinnedMessages.length > 0 && (
              <IconButton
                size="small"
                onClick={handleClearAllClick}
                data-testid="clear-all-button"
                title="Clear all pinned messages"
                aria-label="Clear all pinned messages"
                sx={{
                  color: "#475569",
                  "&:hover": {
                    backgroundColor: "#fee2e2",
                    color: "#b91c1c",
                  },
                }}
              >
                <ClearAllIcon fontSize="small" />
              </IconButton>
            )}
          </Box>
        </Box>

        {isExpanded ? (
          <Box
            data-testid="pinned-messages-scroll-container"
            sx={{
              maxHeight: maxHeight,
              overflowY: "auto",
              padding: "2px 10px",
              "&::-webkit-scrollbar": {
                width: "8px",
              },
              "&::-webkit-scrollbar-track": {
                backgroundColor: "#f1f5f9",
                borderRadius: "8px",
              },
              "&::-webkit-scrollbar-thumb": {
                backgroundColor: "#cbd5e1",
                borderRadius: "8px",
                "&:hover": {
                  backgroundColor: "#94a3b8",
                },
              },
            }}
          >
            <List
              sx={{
                padding: "6px 2px",
                margin: 0,
              }}
            >
              {pinnedMessages.map((message, index) => (
                <ListItem
                  key={`${message.id}-${index}`}
                  disableGutters
                  css={pinnedMessageItemStyles}
                  data-testid="pinned-message-item"
                  className="pinned-message-highlight"
                  sx={{
                    ...(compact && {
                      padding: "10px",
                    }),
                  }}
                >
                  <PushPinIcon data-testid="pin-icon" />
                  <Box
                    sx={{
                      display: "flex",
                      alignItems: "flex-start",
                      gap: 1,
                      flex: 1,
                      minWidth: 0,
                      cursor: "pointer",
                    }}
                    onClick={() => onMessageClick(message.id)}
                    role="button"
                    tabIndex={0}
                    onKeyDown={(e) => {
                      if (e.key === "Enter") {
                        e.preventDefault();
                        onUnpin(message.id);
                      }
                    }}
                  >
                    <Box sx={{ flex: 1, minWidth: 0 }}>
                      {getQuestionPreview(message) ? (
                        <Box sx={{ mb: 0.8 }}>
                          <Typography
                            variant="caption"
                            sx={{
                              color: "#475569",
                              fontWeight: 700,
                              letterSpacing: "0.01em",
                              display: "block",
                              mb: 0.2,
                            }}
                          >
                            Question
                          </Typography>
                          <Typography
                            variant="body2"
                            sx={{
                              color: "#0f172a",
                              lineHeight: 1.45,
                              fontWeight: 500,
                              wordBreak: "break-word",
                              overflow: "hidden",
                              textOverflow: "ellipsis",
                              display: "-webkit-box",
                              WebkitLineClamp: compact ? 1 : 2,
                              WebkitBoxOrient: "vertical",
                            }}
                          >
                            {getQuestionPreview(message)}
                          </Typography>
                        </Box>
                      ) : null}

                      <Typography
                        variant="caption"
                        sx={{
                          color: "#64748b",
                          fontWeight: 700,
                          letterSpacing: "0.01em",
                          display: "block",
                          mb: 0.2,
                        }}
                      >
                        Answer
                      </Typography>
                      <span data-testid="role-badge">{message.role}</span>
                      <Typography
                        data-testid="pinned-message-text"
                        variant="body2"
                        sx={{
                          color: "#1e293b",
                          lineHeight: 1.55,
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
                    onClick={(e) => {
                      e.stopPropagation();
                      onUnpin(message.id);
                    }}
                    onKeyDown={(e) => {
                      if (e.key === "Enter") {
                        e.preventDefault();
                        onUnpin(message.id);
                      }
                    }}
                    data-testid="unpin-button"
                    title="Unpin message"
                    aria-label={`Unpin message: ${message.text.substring(0, 30)}...`}
                    sx={{
                      color: "#64748b",
                      marginLeft: "auto",
                      flexShrink: 0,
                      "&:hover": {
                        backgroundColor: "#fee2e2",
                        color: "#b91c1c",
                      },
                    }}
                  >
                    <CloseIcon fontSize="small" />
                  </IconButton>
                </ListItem>
              ))}
            </List>
          </Box>
        ) : null}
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
