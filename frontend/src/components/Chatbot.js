"use client";

import { useState, useMemo, useEffect, useRef } from "react";
import Image from "next/image";
import Fab from "@mui/material/Fab";
import Paper from "@mui/material/Paper";
import Box from "@mui/material/Box";
import Typography from "@mui/material/Typography";
import IconButton from "@mui/material/IconButton";
import TextField from "@mui/material/TextField";
import Button from "@mui/material/Button";
import List from "@mui/material/List";
import ListItem from "@mui/material/ListItem";
import ListItemButton from "@mui/material/ListItemButton";
import useMediaQuery from "@mui/material/useMediaQuery";
import { useTheme } from "@mui/material/styles";
import { keyframes } from "@emotion/react";
import CloseIcon from "@mui/icons-material/Close";
import ChatBubbleOutlineIcon from "@mui/icons-material/ChatBubbleOutline";
import SendIcon from "@mui/icons-material/Send";
import AddIcon from "@mui/icons-material/Add";
import HistoryIcon from "@mui/icons-material/History";
import MenuIcon from "@mui/icons-material/Menu";
import PushPinIcon from "@mui/icons-material/PushPin";
import PushPinOutlinedIcon from "@mui/icons-material/PushPinOutlined";
import PinnedMessagesPanel from "./PinnedMessagesPanel";
import { createMessagePinManager } from "../lib/messagePinning.mjs";

const DEFAULT_WIDTH = 520;
const DEFAULT_HEIGHT = 560;

const typingBounce = keyframes`
  0%, 60%, 100% { transform: translateY(0); }
  30% { transform: translateY(-4px); }
`;

async function getApiReply(userMessage, history) {
  const res = await fetch("/api/chat", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      message: userMessage,
      history: history.map((m) => ({ role: m.role, text: m.text })),
    }),
  });
  if (!res.ok) throw new Error("Chat API error");
  const data = await res.json();
  return {
    text: data.text || "Sorry, I couldn't find an answer.",
    sources: data.sources || [],
  };
}

function generateId() {
  return `conv-${Date.now()}-${Math.random().toString(36).slice(2, 9)}`;
}

function getConversationTitle(messages) {
  const firstUser = messages.find((m) => m.role === "user");
  if (!firstUser) return "New chat";
  const text = firstUser.text.trim();
  return text.length > 28 ? `${text.slice(0, 28)}...` : text;
}

const GREETING_MESSAGE = {
  role: "assistant",
  text: "Hi! I'm the DalBot 🐯 Ask me anything about programs, admissions, fees, housing, or campus life at Dalhousie!!",
};

export default function Chatbot({
  popupWidth = DEFAULT_WIDTH,
  popupHeight = DEFAULT_HEIGHT,
  title = "Chat",
}) {
  const theme = useTheme();
  const isSmallScreen = useMediaQuery(theme.breakpoints.down("md"));
  const isCompactSend = useMediaQuery(theme.breakpoints.down("sm"));
  const [isOpen, setIsOpen] = useState(false);
  const [historyDrawerOpen, setHistoryDrawerOpen] = useState(false);
  const [conversations, setConversations] = useState([]);
  const [activeConversationId, setActiveConversationId] = useState(null);
  const [inputValue, setInputValue] = useState("");
  const [isTyping, setIsTyping] = useState(false);
  const [pinManager] = useState(() => createMessagePinManager());
  const [pinnedMessages, setPinnedMessages] = useState([]);
  const messagesEndRef = useRef(null);

  const activeConversation = useMemo(
    () => conversations.find((c) => c.id === activeConversationId) ?? null,
    [conversations, activeConversationId]
  );
  const currentMessages = activeConversation?.messages ?? [];

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  };

  useEffect(() => {
    if (currentMessages.length > 0 || isTyping) scrollToBottom();
  }, [currentMessages.length, isTyping]);

  const handleSend = async (e) => {
    e.preventDefault();
    if (!inputValue.trim() || isTyping) return;
    const userText = inputValue.trim();
    const newMsg = { role: "user", text: userText };
    setInputValue("");

    const conversationId = activeConversationId ?? generateId();
    let updatedMessages = [];

    if (activeConversationId === null) {
      updatedMessages = [GREETING_MESSAGE, newMsg];
      setConversations((prev) => [
        ...prev,
        { id: conversationId, messages: updatedMessages },
      ]);
      setActiveConversationId(conversationId);
    } else {
      setConversations((prev) =>
        prev.map((c) => {
          if (c.id === activeConversationId) {
            updatedMessages = [...c.messages, newMsg];
            return { ...c, messages: updatedMessages };
          }
          return c;
        })
      );
    }

    setIsTyping(true);

    try {
      // Pass conversation history (excluding greeting) so backend has context
      const historyForApi = updatedMessages.filter((m) => m.role !== "assistant" || m.text !== GREETING_MESSAGE.text);
      const reply = await getApiReply(userText, historyForApi);
      const botMsg = {
        role: "assistant",
        text: reply.text,
        sources: reply.sources,  // stored on message for future use
      };
      setConversations((prev) =>
        prev.map((c) =>
          c.id === conversationId
            ? { ...c, messages: [...c.messages, botMsg] }
            : c
        )
      );
    } catch (err) {
      const errorMsg = {
        role: "assistant",
        text: "Sorry, I'm having trouble connecting. Please try again in a moment.",
      };
      setConversations((prev) =>
        prev.map((c) =>
          c.id === conversationId
            ? { ...c, messages: [...c.messages, errorMsg] }
            : c
        )
      );
    } finally {
      setIsTyping(false);
    }
  };
  const handleNewChat = () => {
    const newId = generateId();
    setConversations((prev) => [
      ...prev,
      { id: newId, messages: [GREETING_MESSAGE] },
    ]);
    setActiveConversationId(newId);
    setInputValue("");
    if (isSmallScreen) setHistoryDrawerOpen(false);
  };

  const handleSelectConversation = (id) => {
    setActiveConversationId(id);
    setInputValue("");
    if (isSmallScreen) setHistoryDrawerOpen(false);
  };

  const handlePinMessage = (message) => {
    console.log("🔍 Pin clicked on message:", message);
    const messageWithId = { ...message, id: `${activeConversationId}-${currentMessages.indexOf(message)}` };
    console.log("📌 Attempting to pin with ID:", messageWithId.id);
    if (pinManager.pin(messageWithId)) {
      console.log("✅ Pin successful, pinned messages:", pinManager.getPinnedMessages());
      setPinnedMessages(pinManager.getPinnedMessages());
    } else {
      console.log("❌ Pin failed - already pinned?");
    }
  };

  const handleUnpinMessage = (messageId) => {
    console.log("📌 Unpin clicked for ID:", messageId);
    if (pinManager.unpin(messageId)) {
      console.log("✅ Unpin successful");
      setPinnedMessages(pinManager.getPinnedMessages());
    }
  };

  const handleClearAllPins = () => {
    console.log("🗑️ Clear all pins");
    pinManager.clearAll();
    setPinnedMessages([]);
  };

  const isMessagePinned = (message) => {
    const messageId = `${activeConversationId}-${currentMessages.indexOf(message)}`;
    const pinned = pinManager.isPinned(messageId);
    console.log("🔎 Checking if pinned - ID:", messageId, "Pinned:", pinned);
    return pinned;
  };

  const width = typeof popupWidth === "number" ? `${popupWidth}px` : popupWidth;
  const height = typeof popupHeight === "number" ? `${popupHeight}px` : popupHeight;

  return (
    <>
      <Fab
        color="primary"
        aria-label={isOpen ? "Close chat" : "Open chat"}
        onClick={() => {
          setIsOpen((o) => {
            // On first open, create a conversation with the greeting
            if (!o && conversations.length === 0) {
              const newId = generateId();
              setConversations([{ id: newId, messages: [GREETING_MESSAGE] }]);
              setActiveConversationId(newId);
            }
            return !o;
          });
        }}
        sx={{
          position: "fixed",
          bottom: 24,
          right: 24,
          zIndex: 40,
        }}
      >
        {isOpen ? <CloseIcon /> : <ChatBubbleOutlineIcon />}
      </Fab>

      {isOpen && (
        <Paper
          elevation={8}
          sx={{
            position: "fixed",
            bottom: 88,
            right: 24,
            zIndex: 50,
            width,
            height,
            maxWidth: "calc(100vw - 48px)",
            maxHeight: "calc(100vh - 112px)",
            display: "flex",
            flexDirection: "column",
            overflow: "hidden",
            borderRadius: 2,
          }}
        >
          <Box
            sx={{
              display: "flex",
              alignItems: "center",
              justifyContent: "space-between",
              px: 2,
              py: 1.5,
              borderBottom: 1,
              borderColor: "divider",
              bgcolor: "action.hover",
              
            }}
          >
            <Box sx={{ display: "flex", alignItems: "center", gap: 1.5 }}>
              {isSmallScreen && (
                <IconButton
                  size="small"
                  aria-label="Open chat history"
                  onClick={() => setHistoryDrawerOpen(true)}
                  sx={{ mr: 0.5 }}
                >
                  <MenuIcon fontSize="small" />
                </IconButton>
              )}
              <Image
                src="/dalhousie.jfif"
                alt="Dalhousie Logo"
                width={32}
                height={32}
                style={{ borderRadius: 4, objectFit: "cover" }}
              />
              <Typography variant="subtitle1" fontWeight={600}>
                {title}
              </Typography>
            </Box>

            <IconButton
              size="small"
              aria-label="Close"
              onClick={() => setIsOpen(false)}
            >
              <CloseIcon fontSize="small" />
            </IconButton>
          </Box>

          <Box
            sx={{
              flex: 1,
              minHeight: 0,
              display: "flex",
              flexDirection: "row",
              overflow: "hidden",
              position: "relative",
            }}
          >
            {isSmallScreen && historyDrawerOpen && (
              <>
                <Box
                  aria-hidden
                  onClick={() => setHistoryDrawerOpen(false)}
                  sx={{
                    position: "absolute",
                    inset: 0,
                    bgcolor: "rgba(0,0,0,0.4)",
                    zIndex: 10,
                    
                  }}
                />
                <Box
                  sx={{
                    position: "absolute",
                    top: 0,
                    left: 0,
                    bottom: 0,
                    width: 280,
                    
                    maxWidth: "15%",
                    zIndex: 11,
                    bgcolor: "background.paper",
                    boxShadow: 4,
                    display: "flex",
                    flexDirection: "column",
                    overflow: "hidden",
                    
                  }}
                >
                  <Box
                    sx={{
                      px: 1.5,
                      py: 1.5,
                      borderBottom: 1,
                      borderColor: "divider",
                      display: "flex",
                      alignItems: "center",
                      gap: 1,
                      
                    }}
                  >
                    <HistoryIcon fontSize="small" color="action" />
                    <Typography variant="caption" fontWeight={600} color="text.secondary">
                      Chat history
                    </Typography>
                  </Box>
                  <List dense disablePadding sx={{ overflow: "auto", py: 0.5, "& .MuiListItem-root": { mb: 0.5 } }}>
                    <ListItem disablePadding>
                      <ListItemButton
                        selected={activeConversationId === null}
                        onClick={handleNewChat}
                        data-testid="new-conversation-button"
                        sx={{ borderRadius: 1, mx: 0.5, py: 1 }}
                      >
                        <AddIcon fontSize="xxsmall" sx={{ mr: 1 }} />
                        <Typography
                          variant="body2"
                          sx={{
                            fontSize: { xs: "0.9rem", sm: "1rem" },
                            whiteSpace: "nowrap",
                            overflow: "hidden",
                            textOverflow: "ellipsis"
                          }}
                        >
                          New chat
                        </Typography>
                      </ListItemButton>
                    </ListItem>
                    {conversations.map((conv) => (
                      <ListItem key={conv.id} disablePadding>
                        <ListItemButton
                          selected={activeConversationId === conv.id}
                          onClick={() => handleSelectConversation(conv.id)}
                          sx={{ borderRadius: 1, mx: 0.5, py: 1 }}
                        >
                          <Typography
                            variant="body2"
                            noWrap
                            sx={{ flex: 1, minWidth: 0 }}
                          >
                            {getConversationTitle(conv.messages)}
                          </Typography>
                        </ListItemButton>
                      </ListItem>
                    ))}
                  </List>
                </Box>
              </>
            )}

            {!isSmallScreen && (
              <Box
                sx={{
                  width: 100,
                  flexShrink: 0,
                  borderRight: 1,
                  borderColor: "divider",
                  display: "flex",
                  flexDirection: "column",
                  overflow: "hidden",
                  
                }}
              >
                <Box
                  sx={{
                    px: 1.5,
                    py: 1,
                    borderBottom: 1,
                    borderColor: "divider",
                    display: "flex",
                    alignItems: "center",
                    gap: 1,
                  }}
                >
                  <HistoryIcon fontSize="small" color="action" />
                  <Typography
                  variant="caption"
                  fontWeight={600}
                  color="text.secondary"
                  sx={{ fontSize: { sm: "0.7rem", md: "0.75rem" } }}
                >
                  Chat history
                </Typography>
                </Box>
                <List dense disablePadding sx={{ overflow: "auto", py: 0.5, "& .MuiListItem-root": { mb: 0.5 } }}>
                  <ListItem disablePadding>
                    <ListItemButton
                      selected={activeConversationId === null}
                      onClick={handleNewChat}
                      sx={{ borderRadius: 1, mx: 0.5, py: 1 }}
                    >
                      <AddIcon fontSize="xxsmall" sx={{ mr: 1 }} />
                      <Typography variant="body2">New chat</Typography>
                    </ListItemButton>
                  </ListItem>
                  {conversations.map((conv) => (
                    <ListItem key={conv.id} disablePadding>
                      <ListItemButton
                        selected={activeConversationId === conv.id}
                        onClick={() => handleSelectConversation(conv.id)}
                        sx={{ borderRadius: 1, mx: 0.5, py: 1 }}
                      >
                        <Typography
                          variant="body2"
                          noWrap
                          sx={{ flex: 1, minWidth: 0 }}
                        >
                          {getConversationTitle(conv.messages)}
                        </Typography>
                      </ListItemButton>
                    </ListItem>
                  ))}
                </List>
              </Box>
            )}

            <Box
              sx={{
                flex: 1,
                minWidth: 0,
                display: "flex",
                flexDirection: "column",
                overflow: "hidden",
              }}
            >
              {pinnedMessages.length > 0 && (
                <Box sx={{ px: 2, pt: 2, pb: 0 }}>
                  <PinnedMessagesPanel
                    pinnedMessages={pinnedMessages}
                    onUnpin={handleUnpinMessage}
                    onClearAll={handleClearAllPins}
                    compact={isSmallScreen}
                  />
                </Box>
              )}
              <List
                sx={{
                  flex: 1,
                  overflow: "auto",
                  py: 2,
                  px: 2,
                }}
                data-testid="conversation-area"
              >
                {currentMessages.length === 0 && !isTyping ? (
                  <Typography
                    variant="body2"
                    color="text.secondary"
                    textAlign="center"
                    sx={{ py: 4, px: 1 }}
                  >
                    {activeConversationId === null
                      ? "Send a message to start the conversation."
                      : "No messages in this conversation."}
                  </Typography>
                ) : (
                  <>
                    {currentMessages.map((msg, i) => {
                      const msgPinned = isMessagePinned(msg);
                      return (
                        <ListItem
                          key={i}
                          disablePadding
                          sx={{
                            justifyContent: msg.role === "user" ? "flex-end" : "flex-start",
                            mb: 1.5,
                            alignItems: "flex-start",
                            display: "flex",
                            gap: 0.5,
                            ...(msg.role === "user" && {
                              flexDirection: "row-reverse",
                            }),
                          }}
                        >
                          <Box
                            sx={{
                              px: { xs: 1.5, sm: 2 },
                              py: 1.25,
                              borderRadius: 2,
                              bgcolor: msg.role === "user" ? "primary.main" : "action.selected",
                              color: msg.role === "user" ? "primary.contrastText" : "text.primary",
                              // Keep room for the pin button so it stays visible on narrow layouts.
                              maxWidth: "calc(100% - 56px)",
                              minWidth: 0,
                            }}
                            data-testid="pinned-message-item"
                          >
                            <Typography
                              variant="body2"
                              sx={{
                                wordBreak: "break-word",
                                fontSize: { xs: "0.875rem", sm: "0.9rem" },
                              }}
                            >
                              {msg.text}
                            </Typography>
                          </Box>
                          <IconButton
                            size="medium"
                            onClick={() => {
                              console.log("Button clicked for message:", msg);
                              handlePinMessage(msg);
                            }}
                            data-testid="pin-message-button"
                            title={msgPinned ? "Unpin message" : "Pin message"}
                            sx={{
                              color: msgPinned ? "#f39c12" : "#999",
                              flexShrink: 0,
                              mt: 0.25,
                              padding: "12px",
                              border: `2px solid ${msgPinned ? "#f39c12" : "#ddd"}`,
                              borderRadius: "6px",
                              backgroundColor: msgPinned ? "#fff9e6" : "#f5f5f5",
                              transition: "all 0.2s ease",
                              minWidth: "44px",
                              minHeight: "44px",
                              display: "flex",
                              alignItems: "center",
                              justifyContent: "center",
                              "&:hover": {
                                backgroundColor: "#fff3cd",
                                borderColor: "#f39c12",
                                color: "#f39c12",
                                boxShadow: "0 2px 8px rgba(243, 156, 18, 0.3)",
                              },
                            }}
                          >
                            {msgPinned ? (
                              <PushPinIcon
                                sx={{ fontSize: "1.2rem" }}
                                data-testid="pin-icon"
                              />
                            ) : (
                              <PushPinOutlinedIcon
                                sx={{ fontSize: "1.2rem" }}
                                data-testid="pin-icon"
                              />
                            )}
                          </IconButton>
                        </ListItem>
                      );
                    })}
                    {isTyping && (
                      <ListItem
                        disablePadding
                        sx={{ justifyContent: "flex-start", mb: 1.5 }}
                      >
                        <Box
                          sx={{
                            px: { xs: 1.5, sm: 2 },
                            py: 1.25,
                            borderRadius: 2,
                            bgcolor: "action.selected",
                            display: "flex",
                            alignItems: "center",
                            gap: 0.5,
                            minWidth: 52,
                          }}
                          aria-live="polite"
                          role="status"
                        >
                          {[0, 160, 320].map((delay) => (
                            <Box
                              key={delay}
                              sx={{
                                width: 6,
                                height: 6,
                                borderRadius: "50%",
                                bgcolor: "text.secondary",
                                animation: `${typingBounce} 0.6s ease-in-out infinite`,
                                animationDelay: `${delay}ms`,
                              }}
                            />
                          ))}
                        </Box>
                      </ListItem>
                    )}
                    <div ref={messagesEndRef} />
                  </>
                )}
              </List>

              <Box
                component="form"
                onSubmit={handleSend}
                sx={{
                  p: 2,
                  borderTop: 1,
                  borderColor: "divider",
                  display: "flex",
                  gap: 1,
                }}
              >
                <TextField
                  fullWidth
                  size="small"
                  placeholder="Type a message...."
                  value={inputValue}
                  onChange={(e) => setInputValue(e.target.value)}
                  variant="outlined"
                  sx={{ flex: 1 }}
                />
                <Button
                  type="submit"
                  variant="contained"
                  disabled={isTyping}
                  endIcon={!isCompactSend ? <SendIcon /> : null}
                  sx={{ minWidth: isCompactSend ? 48 : 100, px: isCompactSend ? 1 : 2 }}
                  aria-label="Send message"
                  data-testid="send-button"
                >
                  {isCompactSend ? <SendIcon /> : "Send"}
                </Button>
              </Box>
            </Box>
          </Box>
        </Paper>
      )}
    </>
  );
}
