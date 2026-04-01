"use client";

import { useState, useMemo, useEffect, useRef, useCallback } from "react";
import Image from "next/image";
import Box from "@mui/material/Box";
import Typography from "@mui/material/Typography";
import IconButton from "@mui/material/IconButton";
import TextField from "@mui/material/TextField";
import Button from "@mui/material/Button";
import Checkbox from "@mui/material/Checkbox";
import FormControlLabel from "@mui/material/FormControlLabel";
import FormGroup from "@mui/material/FormGroup";
import Link from "@mui/material/Link";
import List from "@mui/material/List";
import ListItem from "@mui/material/ListItem";
import ListItemButton from "@mui/material/ListItemButton";
import Drawer from "@mui/material/Drawer";
import useMediaQuery from "@mui/material/useMediaQuery";
import { useTheme } from "@mui/material/styles";
import { keyframes } from "@emotion/react";
import Snackbar from "@mui/material/Snackbar";
import SendIcon from "@mui/icons-material/Send";
import AddIcon from "@mui/icons-material/Add";
import HistoryIcon from "@mui/icons-material/History";
import MenuIcon from "@mui/icons-material/Menu";
import RefreshIcon from "@mui/icons-material/Refresh";
import HelpOutlineIcon from "@mui/icons-material/HelpOutline";
import LinkIcon from "@mui/icons-material/Link";
import ThumbUpOutlinedIcon from "@mui/icons-material/ThumbUpOutlined";
import ContactSupportOutlinedIcon from "@mui/icons-material/ContactSupportOutlined";
import MicIcon from "@mui/icons-material/Mic";
import StopIcon from "@mui/icons-material/Stop";
import DownloadIcon from "@mui/icons-material/Download";
import PushPinIcon from "@mui/icons-material/PushPin";
import PushPinOutlinedIcon from "@mui/icons-material/PushPinOutlined";
import Tooltip from "@mui/material/Tooltip";
import InputAdornment from "@mui/material/InputAdornment";
import SearchIcon from "@mui/icons-material/Search";
import CloseIcon from "@mui/icons-material/Close";
import LightModeIcon from "@mui/icons-material/LightMode";
import DarkModeIcon from "@mui/icons-material/DarkMode";
import { useThemeMode } from "@/components/ThemeRegistry";
import PinnedMessagesPanel from "./PinnedMessagesPanel";
import { createMessagePinManager } from "../lib/messagePinning.mjs";
import KeyboardArrowDownIcon from "@mui/icons-material/KeyboardArrowDown";
import ExtensionIcon from "@mui/icons-material/Extension";

const SIDEBAR_LEFT_WIDTH = 260;
const SIDEBAR_RIGHT_WIDTH = 260;

const typingBounce = keyframes`
  0%, 60%, 100% { transform: translateY(0); }
  30% { transform: translateY(-4px); }
`;

import { triggerChatHistoryDownload } from "../lib/chatHistory.mjs";
import { loadChatState, saveChatState } from "../lib/chatPersistence.mjs";
import { normalizeQuestionOptions } from "../lib/followUp.mjs";
import {
  getMatchingMessageIndices,
  splitTextForHighlight,
  normalizeSearchQuery,
} from "../lib/conversationSearch.mjs";

async function getSuggestions(userQuery, botResponse) {
  try {
    const res = await fetch("/api/suggestions", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ user_query: userQuery, bot_response: botResponse }),
    });

    const data = await res.json();
    console.log("SUGGESTIONS API RESPONSE:", data);

    if (!res.ok) return [];
    return data.suggestions || [];
  } catch (err) {
    console.error("SUGGESTIONS ERROR:", err);
    return [];
  }
}

async function getChatReply(userMessage, history = [], followUpSelections = [], followUpOther = "") {
  const payload = {
    message: userMessage,
    history: history.map((m) => ({ role: m.role, text: m.text })),
  };
  if (Array.isArray(followUpSelections) && followUpSelections.length > 0) {
    payload.follow_up_selections = followUpSelections;
  }
  if (typeof followUpOther === "string" && followUpOther.trim()) {
    payload.follow_up_other = followUpOther.trim();
  }
  const res = await fetch("/api/chat", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  if (!res.ok) {
    let message = "Chat request failed.";
    try {
      const payload = await res.json();
      if (payload?.error) message = payload.error;
    } catch {
      // Keep default message when payload is not JSON.
    }
    throw new Error(message);
  }
  return res.json();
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
  text: "Hi! I'm the Dalbot 🐯 Ask me anything about programs, admissions, fees, housing, or campus life at Dalhousie!",
};

const DUMMY_FAQ = [
  { q: "How do I apply for admission?", a: "Visit dal.ca/admissions to start your application." },
  { q: "Where is the academic calendar?", a: "Find key dates at dal.ca/academics/academic-calendar." },
  { q: "How do I contact student services?", a: "Reach out via dal.ca/campus-life/student-services." },
  { q: "What are the tuition fees?", a: "See dal.ca/admissions/money-matters for fee details." },
  { q: "How do I reset my password?", a: "Use the IT self-service portal at passwords.dal.ca." },
];

const QUICK_LINKS = [
  { label: "Admissions", href: "https://www.dal.ca/admissions.html" },
  { label: "Academic Calendar", href: "https://self-service.dal.ca/BannerExtensibility/customPage/page/dal.stuweb_academicTimetable" },
  { label: "Dal Life", href: "https://www.dal.ca/campus_life.html" },
  { label: "Library", href: "https://libraries.dal.ca/" },
  { label: "Campus Map", href: "https://www.dal.ca/campus-maps.html" },
  { label: "Tuition & Fees", href: "https://www.dal.ca/admissions/money_matters.html" },
  { label: "DalOnline", href: "https://dalonline.dal.ca/" },
  { label: "Brightspace", href: "https://dal.brightspace.com/" },
];

function ReactionRow({ messageKey, reaction, onHelpful, onSupport }) {
  return (
    <Box
      sx={{
        display: "flex",
        alignItems: "center",
        gap: 1,
        mt: 0.75,
        ml: 0.5,
      }}
    >
      <Button
        size="small"
        variant="text"
        startIcon={<ThumbUpOutlinedIcon fontSize="small" />}
        onClick={() => onHelpful(messageKey)}
        sx={{
          minWidth: 0,
          px: 1,
          py: 0.25,
          fontSize: "0.75rem",
          textTransform: "none",
          color: reaction === "helpful" ? "primary.main" : "text.secondary",
        }}
      >
        Helpful response
      </Button>
      <Button
        size="small"
        variant="text"
        startIcon={<ContactSupportOutlinedIcon fontSize="small" />}
        onClick={() => onSupport(messageKey)}
        sx={{
          minWidth: 0,
          px: 1,
          py: 0.25,
          fontSize: "0.75rem",
          textTransform: "none",
          color: reaction === "support" ? "primary.main" : "text.secondary",
        }}
      >
        Contact support
      </Button>
    </Box>
  );
}

export default function ChatLayout({ title = "Dalhousie Chat" }) {
  const theme = useTheme();
  const { mode, toggleTheme } = useThemeMode();
  const isRightDrawerBreakpoint = useMediaQuery(theme.breakpoints.down("md"));
  const isLeftDrawerBreakpoint = useMediaQuery(theme.breakpoints.down("sm"));
  const isCompactSend = useMediaQuery(theme.breakpoints.down("sm"));

  const [historyDrawerOpen, setHistoryDrawerOpen] = useState(false);
  const [faqDrawerOpen, setFaqDrawerOpen] = useState(false);
  const initialId = generateId();
  const [conversations, setConversations] = useState([
    { id: initialId, messages: [GREETING_MESSAGE] },
  ]);
  const [activeConversationId, setActiveConversationId] = useState(initialId);
  const [inputValue, setInputValue] = useState("");
  const [isTyping, setIsTyping] = useState(false);
  const [reactions, setReactions] = useState({});
  const [snack, setSnack] = useState({ open: false, message: "" });
  const [refreshLoading, setRefreshLoading] = useState(false);
  const [isListening, setIsListening] = useState(false);
  const [lastUpdated, setLastUpdated] = useState(null);
  const [nextScheduled, setNextScheduled] = useState(null);
  const [suggestions, setSuggestions] = useState([]);
  const [selectedClarifyOptions, setSelectedClarifyOptions] = useState([]);
  const [clarifyOtherText, setClarifyOtherText] = useState("");
  const [pinManager] = useState(() => createMessagePinManager());
  const [pinnedMessages, setPinnedMessages] = useState([]);
  const [pendingScrollMessageId, setPendingScrollMessageId] = useState(null);
  const [storageReady, setStorageReady] = useState(false);
  const [conversationSearchQuery, setConversationSearchQuery] = useState("");
  const messagesEndRef = useRef(null);
  const messageRefs = useRef({});
  const recognitionRef = useRef(null);
  const [showScrollButton, setShowScrollButton] = useState(false);
  const listRef = useRef(null);
  const [extensionModalOpen, setExtensionModalOpen] = useState(false);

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

  useEffect(() => {
    if (typeof window === "undefined") return;
    const saved = loadChatState();
    if (saved) {
      setConversations(saved.conversations);
      const aid = saved.activeConversationId;
      const nextActive =
        aid && saved.conversations.some((c) => c.id === aid)
          ? aid
          : saved.conversations[0].id;
      setActiveConversationId(nextActive);
      setReactions(
        saved.reactions && typeof saved.reactions === "object" ? saved.reactions : {}
      );
      pinManager.clearAll();
      for (const m of saved.pinnedMessages || []) {
        if (m?.id) pinManager.pin(m);
      }
      setPinnedMessages(pinManager.getPinnedMessages());
    }
    setStorageReady(true);
  }, [pinManager]);

  useEffect(() => {
    if (!storageReady) return;
    saveChatState({
      conversations,
      activeConversationId,
      pinnedMessages,
      reactions,
    });
  }, [storageReady, conversations, activeConversationId, pinnedMessages, reactions]);

  useEffect(() => {
    setConversationSearchQuery("");
  }, [activeConversationId]);

  const activeConversation = useMemo(
    () => conversations.find((c) => c.id === activeConversationId) ?? null,
    [conversations, activeConversationId]
  );
  const currentMessages = activeConversation?.messages ?? [];
  const searchMatchIndices = useMemo(
    () => getMatchingMessageIndices(currentMessages, conversationSearchQuery),
    [currentMessages, conversationSearchQuery]
  );
  const activePinnedMessages = useMemo(() => {
    if (!activeConversationId) return [];
    const prefix = `${activeConversationId}-`;
    return pinnedMessages.filter((msg) => typeof msg?.id === "string" && msg.id.startsWith(prefix));
  }, [pinnedMessages, activeConversationId]);
  const latestMessage = currentMessages.length > 0 ? currentMessages[currentMessages.length - 1] : null;
  const latestAssistantMessage = latestMessage?.role === "assistant" ? latestMessage : null;
  const clarificationDropupOptions = useMemo(
    () => normalizeQuestionOptions(latestAssistantMessage?.follow_up_options ?? []),
    [latestAssistantMessage]
  );
  const showClarificationDropup = Boolean(
    latestAssistantMessage?.needs_clarification && clarificationDropupOptions.length > 0
  );
  const canSubmitClarification = Boolean(
    selectedClarifyOptions.length > 0 &&
    (!selectedClarifyOptions.includes("__other__") || clarifyOtherText.trim())
  );

  const toggleClarifyOption = (option) => {
    setSelectedClarifyOptions((prev) =>
      prev.includes(option) ? prev.filter((v) => v !== option) : [...prev, option]
    );
  };

  const scrollToBottom = useCallback(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, []);

  useEffect(() => {
    if (currentMessages.length > 0 || isTyping) scrollToBottom();
  }, [currentMessages.length, isTyping, scrollToBottom]);

  useEffect(() => {
    if (typeof window === "undefined") return;
    const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!SpeechRecognition) return;
    const recognition = new SpeechRecognition();
    recognition.continuous = true;
    recognition.interimResults = true;
    recognition.lang = "en-US";
    recognition.onresult = (e) => {
      const last = e.results[e.results.length - 1];
      if (last?.isFinal && last[0]?.transcript) {
        const transcript = last[0].transcript.trim();
        if (transcript) {
          setInputValue((prev) => (prev ? `${prev} ${transcript}` : transcript));
        }
      }
    };
    recognition.onend = () => setIsListening(false);
    recognition.onerror = (e) => {
      if (e.error !== "aborted") setSnack({ open: true, message: "Speech recognition error. Please Try again." });
      setIsListening(false);
    };
    recognitionRef.current = recognition;
    return () => {
      try {
        recognition.abort();
      } catch (_) { }
      recognitionRef.current = null;
    };
  }, []);

  const toggleSpeechInput = () => {
    const recognition = recognitionRef.current;
    if (!recognition) {
      setSnack({ open: true, message: "Speech recognition is not supported in this browser." });
      return;
    }
    if (isListening) {
      recognition.stop();
      setIsListening(false);
    } else {
      try {
        recognition.start();
        setIsListening(true);
      } catch (e) {
        setSnack({ open: true, message: "Could not start microphone." });
      }
    }
  };

  const handleSend = (e) => {
    setSuggestions([]);
    e.preventDefault();

    if (showClarificationDropup) {
      if (!canSubmitClarification || isTyping) return;
      handleClarificationSubmit();
      return;
    }

    if (!inputValue.trim() || isTyping) return;
    const userText = inputValue.trim();
    const newMsg = { role: "user", text: userText };
    setInputValue("");

    const conversationId = activeConversationId ?? generateId();

    if (activeConversationId === null) {
      setConversations((prev) => [...prev, { id: conversationId, messages: [newMsg] }]);
      setActiveConversationId(conversationId);
    } else {
      setConversations((prev) =>
        prev.map((c) =>
          c.id === activeConversationId ? { ...c, messages: [...c.messages, newMsg] } : c
        )
      );
    }

    setIsTyping(true);
    const historyForApi = activeConversationId
      ? (conversations.find((c) => c.id === activeConversationId)?.messages ?? [])
      : [];
    const fullHistory = [...historyForApi, newMsg];
    getChatReply(userText, fullHistory)
      .then(({ text, sources, follow_up_options, needs_clarification }) => {
        const botMsg = {
          role: "assistant",
          text,
          sources: sources || [],
          follow_up_options: follow_up_options || [],
          needs_clarification: Boolean(needs_clarification),
        };
        setConversations((prev) =>
          prev.map((c) => (c.id === conversationId ? { ...c, messages: [...c.messages, botMsg] } : c))
        );
        return getSuggestions(userText, text);
      })
      .then((suggestions) => {
        setSuggestions(suggestions);
      })
      .catch((error) => {
        const fallbackText = "Sorry, I couldn't connect to the AI service. Check that the backend is running on port 8000.";
        const botMsg = {
          role: "assistant",
          text: error?.message || fallbackText,
          sources: [],
          follow_up_options: [],
          needs_clarification: false,
        };
        setConversations((prev) =>
          prev.map((c) => (c.id === conversationId ? { ...c, messages: [...c.messages, botMsg] } : c))
        );
      })
      .finally(() => setIsTyping(false));
  };

  const handleClarificationSubmit = () => {
    if (isTyping || !activeConversationId) return;

    const usingOther = selectedClarifyOptions.includes("__other__");
    const selectedQuestions = selectedClarifyOptions.filter((opt) => opt !== "__other__");
    const otherText = usingOther ? clarifyOtherText.trim() : "";
    if (selectedQuestions.length === 0 && !otherText) return;

    const allParts = [...selectedQuestions];
    if (otherText) allParts.push(otherText);
    const chosen = allParts.join(" | ");

    const newMsg = { role: "user", text: chosen };
    setConversations((prev) =>
      prev.map((c) =>
        c.id === activeConversationId ? { ...c, messages: [...c.messages, newMsg] } : c
      )
    );

    setSelectedClarifyOptions([]);
    setClarifyOtherText("");
    setIsTyping(true);

    const historyForApi = conversations.find((c) => c.id === activeConversationId)?.messages ?? [];
    const fullHistory = [...historyForApi, newMsg];
    const followUpSelections = selectedQuestions;
    const followUpOther = otherText;

    getChatReply(chosen, fullHistory, followUpSelections, followUpOther)
      .then(({ text, sources, follow_up_options, needs_clarification }) => {
        const botMsg = {
          role: "assistant",
          text,
          sources: sources || [],
          follow_up_options: follow_up_options || [],
          needs_clarification: Boolean(needs_clarification),
        };
        setConversations((prev) =>
          prev.map((c) =>
            c.id === activeConversationId ? { ...c, messages: [...c.messages, botMsg] } : c
          )
        );
      })
      .catch((error) => {
        const fallbackText = "Sorry, I couldn't connect to the AI service. Check that the backend is running on port 8000.";
        const botMsg = {
          role: "assistant",
          text: error?.message || fallbackText,
          sources: [],
          follow_up_options: [],
          needs_clarification: false,
        };
        setConversations((prev) =>
          prev.map((c) =>
            c.id === activeConversationId ? { ...c, messages: [...c.messages, botMsg] } : c
          )
        );
      })
      .finally(() => setIsTyping(false));
  };

  const handleNewChat = () => {
    const newId = generateId();
    setConversations((prev) => [
      ...prev,
      { id: newId, messages: [GREETING_MESSAGE] },
    ]);
    setActiveConversationId(newId);
    setInputValue("");
    setHistoryDrawerOpen(false);
  };

  const handleDownload = (conv) => {
    triggerChatHistoryDownload({
      title: getConversationTitle(conv.messages),
      messages: conv.messages,
    });
  };

  const handleSelectConversation = (id) => {
    setActiveConversationId(id);
    setInputValue("");
    setHistoryDrawerOpen(false);
  };

  const handleSuggestionClick = (question) => {
    setSuggestions([]);
    if (isTyping) return;
    const newMsg = { role: "user", text: question };
    const conversationId = activeConversationId ?? generateId();

    setConversations((prev) =>
      prev.map((c) =>
        c.id === activeConversationId
          ? { ...c, messages: [...c.messages, newMsg] }
          : c
      )
    );

    setIsTyping(true);
    const historyForApi = conversations.find((c) => c.id === activeConversationId)?.messages ?? [];
    getChatReply(question, [...historyForApi, newMsg])
      .then(async ({ text, sources }) => {
        const suggestions = await getSuggestions(question, text);
        const botMsg = { role: "assistant", text, sources: sources || [] };
        setConversations((prev) =>
          prev.map((c) =>
            c.id === conversationId
              ? { ...c, messages: [...c.messages, botMsg] }
              : c
          )
        );
        setSuggestions(suggestions);
      })
      .catch(() => {
        setConversations((prev) =>
          prev.map((c) =>
            c.id === conversationId
              ? {
                ...c,
                messages: [
                  ...c.messages,
                  { role: "assistant", text: "Sorry, I couldn't connect.", sources: [], suggestions: [] },
                ],
              }
              : c
          )
        );
      })
      .finally(() => setIsTyping(false));
  };

  const isMessagePinned = (messageKey) => pinManager.isPinned(messageKey);

  const getRelatedUserQuestion = (assistantMessageKey) => {
    const match = String(assistantMessageKey).match(/^(.*)-(\d+)$/);
    if (!match) return "";

    const conversationId = match[1];
    const assistantIndex = Number(match[2]);
    if (!Number.isInteger(assistantIndex) || assistantIndex < 0) return "";

    const conversation = conversations.find((c) => c.id === conversationId);
    if (!conversation?.messages?.length) return "";

    for (let i = assistantIndex - 1; i >= 0; i -= 1) {
      const prior = conversation.messages[i];
      if (prior?.role === "user" && typeof prior.text === "string" && prior.text.trim()) {
        return prior.text.trim();
      }
    }
    return "";
  };

  const handleTogglePin = (messageKey, message) => {
    if (pinManager.isPinned(messageKey)) {
      pinManager.unpin(messageKey);
    } else {
      pinManager.pin({
        ...message,
        id: messageKey,
        relatedQuestion: getRelatedUserQuestion(messageKey),
      });
    }
    setPinnedMessages(pinManager.getPinnedMessages());
  };

  const handleUnpinMessage = (messageId) => {
    if (pinManager.unpin(messageId)) {
      setPinnedMessages(pinManager.getPinnedMessages());
    }
  };

  const handleClearAllPins = () => {
    if (!activeConversationId) return;
    const prefix = `${activeConversationId}-`;
    pinnedMessages.forEach((msg) => {
      if (typeof msg?.id === "string" && msg.id.startsWith(prefix)) {
        pinManager.unpin(msg.id);
      }
    });
    setPinnedMessages(pinManager.getPinnedMessages());
  };

  const scrollToMessage = useCallback((messageId) => {
    const target = messageRefs.current[messageId];
    if (!target) return false;
    target.scrollIntoView({ behavior: "smooth", block: "center" });
    return true;
  }, []);

  const handlePinnedMessageClick = (messageId) => {
    if (!messageId) return;
    const match = String(messageId).match(/^(.*)-(\d+)$/);
    if (!match) return;

    const messageConversationId = match[1];
    setPendingScrollMessageId(messageId);

    if (messageConversationId !== activeConversationId) {
      setActiveConversationId(messageConversationId);
    } else {
      requestAnimationFrame(() => {
        if (scrollToMessage(messageId)) {
          setPendingScrollMessageId(null);
        }
      });
    }
  };

  useEffect(() => {
    if (!pendingScrollMessageId) return;
    const raf = requestAnimationFrame(() => {
      if (scrollToMessage(pendingScrollMessageId)) {
        setPendingScrollMessageId(null);
      }
    });
    return () => cancelAnimationFrame(raf);
  }, [pendingScrollMessageId, activeConversationId, currentMessages.length, scrollToMessage]);

  useEffect(() => {
    const list = listRef.current;
    if (!list) return;
    const handleScroll = () => {
      const { scrollTop, scrollHeight, clientHeight } = list;
      setShowScrollButton(scrollHeight - scrollTop - clientHeight > 100);
    };
    list.addEventListener("scroll", handleScroll);
    return () => list.removeEventListener("scroll", handleScroll);
  }, []);

  const handleReaction = async (messageKey, type) => {
    setReactions((prev) => ({ ...prev, [messageKey]: type }));

    if (type === "helpful") {
      setSnack({ open: true, message: "Thanks for your feedback." });
      return;
    }

    // SUPPORT BUTTON LOGIC
    try {
      const res = await fetch("/api/support");

      if (!res.ok) {
        setSnack({ open: true, message: "Could not load support info." });
        return;
      }

      const data = await res.json();

      const supportMessage = {
        role: "assistant",
        text: data.content || "Support information unavailable."
      };

      setConversations((prev) =>
        prev.map((c) =>
          c.id === activeConversationId
            ? { ...c, messages: [...c.messages, supportMessage] }
            : c
        )
      );

    } catch (error) {
      setSnack({ open: true, message: "Error connecting to support service." });
    }
  };

  // Refresh handler kept for admin page (not shown to regular users)
  const handleRefreshClick = async () => {
    if (refreshLoading) return;
    setRefreshLoading(true);
    setSnack({ open: true, message: "Scraping started..." });

    try {
      const res = await fetch("/api/dal-info", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          scope: "all",
          max_pages: 1000,
          incremental: true,
          download_files: true,
        }),
      });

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

  const leftSidebarContent = (
    <>
      <Box
        sx={{
          px: 2,
          py: 1.5,
          borderBottom: 1,
          borderColor: "divider",
          display: "flex",
          alignItems: "center",
          gap: 1,
        }}
      >
        <HistoryIcon fontSize="small" color="action" />
        <Typography variant="subtitle2" fontWeight={600} color="text.secondary">
          Chat history
        </Typography>
      </Box>
      <List dense disablePadding sx={{ overflow: "auto", py: 1, flex: 1, minHeight: 0 }}>
        <ListItem disablePadding sx={{ mb: 0.5 }}>
          <ListItemButton
            selected={activeConversationId === null}
            onClick={handleNewChat}
            sx={{ borderRadius: 1, mx: 1, py: 1.25 }}
          >
            <AddIcon fontSize="small" sx={{ mr: 1.5 }} />
            <Typography variant="body2" fontWeight={500}>
              New chat
            </Typography>
          </ListItemButton>
        </ListItem>
        {conversations.map((conv) => (
          <ListItem key={conv.id} disablePadding sx={{ mb: 0.5 }}>
            <ListItemButton
              selected={activeConversationId === conv.id}
              onClick={() => handleSelectConversation(conv.id)}
              sx={{ borderRadius: 1, mx: 1, py: 1, flex: 1, minWidth: 0 }}
            >
              <Typography variant="body2" noWrap sx={{ flex: 1, minWidth: 0 }}>
                {getConversationTitle(conv.messages)}
              </Typography>
            </ListItemButton>
            <Tooltip title="Download chat history" placement="right">
              <IconButton
                size="small"
                aria-label="Download chat history"
                onClick={(e) => { e.stopPropagation(); handleDownload(conv); }}
                sx={{ mr: 1, flexShrink: 0 }}
              >
                <DownloadIcon fontSize="small" />
              </IconButton>
            </Tooltip>
          </ListItem>
        ))}
      </List>
    </>
  );

  const rightSidebarContent = (
    <Box sx={{ display: "flex", flexDirection: "column", height: "100%", overflow: "hidden" }}>
      <Box sx={{ px: 2, py: 1.5, borderBottom: 1, borderColor: "divider" }}>
        <Typography variant="subtitle2" fontWeight={600} color="text.secondary">
          FAQ
        </Typography>
      </Box>
      <List dense disablePadding sx={{ overflow: "auto", py: 1 }}>
        {DUMMY_FAQ.map((faq, i) => (
          <ListItem key={i} disablePadding sx={{ flexDirection: "column", alignItems: "stretch", mb: 1 }}>
            <Typography variant="body2" fontWeight={500} sx={{ px: 2, py: 0.5 }}>
              {faq.q}
            </Typography>
            <Typography variant="caption" color="text.secondary" sx={{ px: 2, pb: 1 }}>
              {faq.a}
            </Typography>
          </ListItem>
        ))}
      </List>
      <Box sx={{ px: 2, py: 1.5, borderTop: 1, borderColor: "divider" }}>
        <Typography variant="subtitle2" fontWeight={600} color="text.secondary">
          Quick links
        </Typography>
      </Box>
      <List dense disablePadding sx={{ overflow: "auto", py: 1 }}>
        {QUICK_LINKS.map((link, i) => (
          <ListItem key={i} disablePadding>
            <ListItemButton component="a" href={link.href} target="_blank" rel="noopener noreferrer" sx={{ borderRadius: 1, mx: 1 }}>
              <LinkIcon fontSize="small" sx={{ mr: 1 }} />
              <Typography variant="body2">{link.label}</Typography>
            </ListItemButton>
          </ListItem>
        ))}
      </List>
      <Box
        sx={{
          borderTop: 1,
          borderColor: "divider",
          px: 2,
          py: 1.5,
          flexShrink: 0,
        }}
      >
        <Typography variant="caption" color="text.secondary" sx={{ display: "block", mb: 0.5 }}>
          Last updated: {lastUpdated ? new Date(lastUpdated).toLocaleDateString() : "N/A"}
        </Typography>
        <Typography variant="caption" color="text.secondary" sx={{ display: "block" }}>
          Next update: {nextScheduled ? new Date(nextScheduled).toLocaleDateString() : "N/A"}
        </Typography>
      </Box>
    </Box>
  );

  const ExtensionInstallModal = (
    <Drawer
      anchor="bottom"
      open={extensionModalOpen}
      onClose={() => setExtensionModalOpen(false)}
      sx={{ "& .MuiDrawer-paper": { borderTopLeftRadius: 12, borderTopRightRadius: 12, p: 3, maxWidth: 520, mx: "auto" } }}
    >
      <Box sx={{ display: "flex", justifyContent: "space-between", alignItems: "center", mb: 2 }}>
        <Typography variant="h6" fontWeight={600}>🧩 Install the Browser Extension</Typography>
        <IconButton size="small" onClick={() => setExtensionModalOpen(false)}><CloseIcon /></IconButton>
      </Box>
      <Typography variant="body2" color="text.secondary" sx={{ mb: 2 }}>
        The Dalbot extension lets you ask questions without opening this page, it lives in your Chrome toolbar.
      </Typography>
      <Box component="ol" sx={{ pl: 2.5, m: 0, "& li": { mb: 1.5 } }}>
        <li>
          <Typography variant="body2">
            <Link href="/downloads/browser-extension.zip" download sx={{ fontWeight: 600 }}>
              Download the extension ZIP
            </Link>
            {" "}- save it somewhere easy to find
          </Typography>
        </li>
        <li>
          <Typography variant="body2">Unzip (extract) the downloaded file</Typography>
        </li>
        <li>
          <Typography variant="body2">
            Open Chrome and go to{" "}
            <Box component="code" sx={{ bgcolor: "action.selected", px: 0.75, py: 0.25, borderRadius: 1, fontSize: "0.8rem" }}>
              chrome://extensions
            </Box>
          </Typography>
        </li>
        <li>
          <Typography variant="body2">
            Toggle on <strong>Developer Mode</strong> in the top-right corner
          </Typography>
        </li>
        <li>
          <Typography variant="body2">
            Click <strong>Load unpacked</strong> and select the unzipped folder
          </Typography>
        </li>
        <li>
          <Typography variant="body2">
            The 🐯 Dalbot icon will appear in your Chrome toolbar - click it to start chatting!
          </Typography>
        </li>
      </Box>
      <Button
        variant="contained"
        href="/downloads/browser-extension.zip"
        download
        startIcon={<DownloadIcon />}
        sx={{ mt: 3, borderRadius: 2, textTransform: "none" }}
      >
        Download Extension
      </Button>
    </Drawer>
  );

  return (
    <Box
      sx={{
        display: "flex",
        flexDirection: "column",
        height: "100vh",
        overflow: "hidden",
        bgcolor: "background.default",
      }}
    >
      <Box
        sx={{
          flexShrink: 0,
          display: "flex",
          alignItems: "center",
          justifyContent: "space-between",
          px: 2,
          py: 1.5,
          borderBottom: 1,
          borderColor: "divider",
          bgcolor: "background.paper",
          minHeight: 56,
          width: "100%",
        }}
      >
        <Box sx={{ display: "flex", alignItems: "center", gap: 1.5 }}>
          {isLeftDrawerBreakpoint && (
            <IconButton
              size="small"
              aria-label="Open chat history"
              onClick={() => setHistoryDrawerOpen(true)}
            >
              <MenuIcon />
            </IconButton>
          )}
          <Image
            src="/dalhousie.jfif"
            alt="Dalhousie Logo"
            width={36}
            height={36}
            style={{ borderRadius: 8, objectFit: "cover" }}
          />
          <Typography variant="h6" fontWeight={600}>
            {title}
          </Typography>
        </Box>

        <Box sx={{ display: "flex", alignItems: "center", gap: 0.5 }}>
          <Tooltip title="Get browser extension">
            <IconButton size="small" aria-label="Install browser extension" onClick={() => setExtensionModalOpen(true)}>
              <ExtensionIcon />
            </IconButton>
          </Tooltip>
          <Tooltip title={mode === "light" ? "Switch to dark mode" : "Switch to light mode"}>
            <IconButton
              size="small"
              aria-label="Toggle theme"
              onClick={toggleTheme}
            >
              {mode === "dark" ? <LightModeIcon /> : <DarkModeIcon />}
            </IconButton>
          </Tooltip>
          {isRightDrawerBreakpoint && (
            <IconButton
              size="small"
              aria-label="Open FAQ and quick links"
              onClick={() => setFaqDrawerOpen(true)}
            >
              <HelpOutlineIcon />
            </IconButton>
          )}
        </Box>
      </Box>
      <Box sx={{ flex: 1, minHeight: 0, display: "flex", overflow: "hidden" }}>
        {!isLeftDrawerBreakpoint && (
          <Box
            sx={{
              width: SIDEBAR_LEFT_WIDTH,
              flexShrink: 0,
              borderRight: 1,
              borderColor: "divider",
              bgcolor: "background.paper",
              display: "flex",
              flexDirection: "column",
              overflow: "hidden",
            }}
          >
            {leftSidebarContent}
          </Box>
        )}

        <Drawer
          anchor="left"
          open={historyDrawerOpen && isLeftDrawerBreakpoint}
          onClose={() => setHistoryDrawerOpen(false)}
          sx={{ "& .MuiDrawer-paper": { width: Math.min(SIDEBAR_LEFT_WIDTH, 280), boxSizing: "border-box" } }}
        >
          <Box sx={{ height: "100%", display: "flex", flexDirection: "column", bgcolor: "background.paper" }}>
            {leftSidebarContent}
          </Box>
        </Drawer>

        <Box
          sx={{
            flex: 1,
            minWidth: 0,
            display: "flex",
            flexDirection: "column",
            overflow: "hidden",
            bgcolor: "background.default",
          }}
        >
          {activePinnedMessages.length > 0 && (
            <Box sx={{ px: 2, pt: 2, pb: 0 }}>
              <PinnedMessagesPanel
                pinnedMessages={activePinnedMessages}
                onUnpin={handleUnpinMessage}
                onClearAll={handleClearAllPins}
                onMessageClick={handlePinnedMessageClick}
                compact={isLeftDrawerBreakpoint}
              />
            </Box>
          )}
          <Box sx={{ px: 2, pt: activePinnedMessages.length ? 1 : 2, pb: 0, flexShrink: 0 }}>
            <TextField
              fullWidth
              size="small"
              placeholder="Search this conversation"
              value={conversationSearchQuery}
              onChange={(e) => setConversationSearchQuery(e.target.value)}
              aria-label="Search this conversation"
              InputProps={{
                startAdornment: (
                  <InputAdornment position="start">
                    <SearchIcon fontSize="small" color="action" aria-hidden />
                  </InputAdornment>
                ),
                endAdornment: conversationSearchQuery ? (
                  <InputAdornment position="end">
                    <IconButton
                      size="small"
                      aria-label="Clear search"
                      onClick={() => setConversationSearchQuery("")}
                      edge="end"
                    >
                      <CloseIcon fontSize="small" />
                    </IconButton>
                  </InputAdornment>
                ) : null,
              }}
            />
            {searchMatchIndices?.length === 0 && normalizeSearchQuery(conversationSearchQuery) ? (
              <Typography variant="caption" color="text.secondary" sx={{ display: "block", mt: 0.75 }}>
                No messages match your search.
              </Typography>
            ) : null}
          </Box>
          <List
            ref={listRef}
            sx={{
              flex: 1,
              overflow: "auto",
              py: 2,
              px: 2,
              display: "flex",
              flexDirection: "column",
              position: "relative",
            }}
          >
            {currentMessages.length === 0 && !isTyping ? (
              <Box
                sx={{
                  flex: 1,
                  display: "flex",
                  flexDirection: "column",
                  alignItems: "center",
                  justifyContent: "center",
                  py: 4,
                }}
              >
                <Typography variant="h4" fontWeight={600} gutterBottom sx={{ textAlign: "center" }}>
                  How can I help you?
                </Typography>
                <Typography variant="body1" color="text.secondary" sx={{ textAlign: "center", maxWidth: 400 }}>
                  Ask anything about Dalhousie University. Type your question below.
                </Typography>
              </Box>
            ) : (
              <>
                {currentMessages.map((msg, i) => {
                  const messageKey = `${activeConversationId}-${i}`;
                  const messagePinned = isMessagePinned(messageKey);
                  const canPinMessage = !(
                    msg.role === "assistant" && i === 0 && msg.text === GREETING_MESSAGE.text
                  );
                  const searchActive = searchMatchIndices !== null;
                  const rowDimmed = searchActive && !searchMatchIndices.includes(i);
                  const showTextHighlight =
                    searchActive && searchMatchIndices.includes(i) && typeof msg.text === "string";
                  return (
                    <Box
                      key={i}
                      ref={(el) => {
                        if (el) {
                          messageRefs.current[messageKey] = el;
                        } else {
                          delete messageRefs.current[messageKey];
                        }
                      }}
                      sx={{
                        display: "flex",
                        flexDirection: "column",
                        alignItems: msg.role === "user" ? "flex-end" : "flex-start",
                        mb: 2,
                        opacity: rowDimmed ? 0.38 : 1,
                        transition: "opacity 0.2s ease",
                      }}
                    >
                      <Box
                        sx={{
                          maxWidth: { xs: "92%", sm: "85%" },
                          px: 2,
                          py: 1.25,
                          pr: msg.role === "assistant" ? 6 : 2,
                          borderRadius: 2,
                          bgcolor: msg.role === "user" ? "primary.main" : "action.selected",
                          color: msg.role === "user" ? "primary.contrastText" : "text.primary",
                          position: "relative",
                        }}
                      >
                        {msg.role === "assistant" && canPinMessage && (
                          <Tooltip title={messagePinned ? "Unpin message" : "Pin message"}>
                            <IconButton
                              size="small"
                              onClick={() => handleTogglePin(messageKey, msg)}
                              aria-label={messagePinned ? "Unpin message" : "Pin message"}
                              sx={{
                                position: "absolute",
                                top: 6,
                                right: 6,
                                color: messagePinned ? "warning.main" : "text.secondary",
                              }}
                            >
                              {messagePinned ? <PushPinIcon fontSize="small" /> : <PushPinOutlinedIcon fontSize="small" />}
                            </IconButton>
                          </Tooltip>
                        )}
                        <Typography
                          variant="body2"
                          component="div"
                          sx={{
                            wordBreak: "break-word",
                            fontSize: { xs: "0.875rem", sm: "0.9rem" },
                            whiteSpace: "pre-line",
                          }}
                        >
                          {showTextHighlight
                            ? splitTextForHighlight(msg.text, conversationSearchQuery).map((part, j) =>
                              part.highlight ? (
                                <Box
                                  key={`hl-${j}`}
                                  component="mark"
                                  sx={{
                                    bgcolor: "warning.light",
                                    color: "inherit",
                                    px: 0.25,
                                    borderRadius: 0.5,
                                  }}
                                >
                                  {part.text}
                                </Box>
                              ) : (
                                <span key={`tx-${j}`}>{part.text}</span>
                              )
                            )
                            : msg.text}
                        </Typography>
                        {msg.role === "assistant" && msg.sources && msg.sources.length > 0 && (
                          <Box sx={{ mt: 1.5, pt: 1, borderTop: 1, borderColor: "divider" }}>
                            <Typography variant="caption" sx={{ fontWeight: 600, display: "block", mb: 0.5 }}>
                              Sources:
                            </Typography>
                            {msg.sources.map((s, idx) => (
                              <Typography key={idx} variant="caption" component="div" sx={{ mb: 0.25 }}>
                                <Link
                                  href={s.url}
                                  target="_blank"
                                  rel="noopener noreferrer"
                                  sx={{
                                    color: "inherit",
                                    textDecoration: "underline",
                                    "&:hover": { opacity: 0.8 },
                                  }}
                                >
                                  {s.title} ({s.category})
                                </Link>
                              </Typography>
                            ))}
                          </Box>
                        )}
                      </Box>
                      {msg.role === "assistant" && (
                        <ReactionRow
                          messageKey={`${activeConversationId}-${i}`}
                          reaction={reactions[`${activeConversationId}-${i}`]}
                          onHelpful={(k) => handleReaction(k, "helpful")}
                          onSupport={(k) => handleReaction(k, "support")}
                        />
                      )}
                    </Box>
                  );
                })}
                {isTyping && (
                  <Box sx={{ display: "flex", justifyContent: "flex-start", mb: 2 }}>
                    <Box
                      sx={{
                        px: 2,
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
                  </Box>
                )}
                <div ref={messagesEndRef} />
              </>
            )}
          </List>

          {showScrollButton && (
            <Box
              sx={{
                display: "flex",
                justifyContent: "center",
                pb: 1,
              }}
            >
              <Tooltip title="Scroll to latest message">
                <IconButton
                  size="small"
                  onClick={scrollToBottom}
                  aria-label="Scroll to bottom"
                  sx={{
                    bgcolor: "background.paper",
                    border: 1,
                    borderColor: "divider",
                    boxShadow: 2,
                    "&:hover": { bgcolor: "action.hover" },
                  }}
                >
                  <KeyboardArrowDownIcon fontSize="small" />
                </IconButton>
              </Tooltip>
            </Box>
          )}

          {!isTyping && suggestions.length > 0 && (
            <Box
              sx={{
                px: 2,
                pb: 1,
                display: "flex",
                flexWrap: "wrap",
                gap: 1,
                justifyContent: "center",
              }}
            >
              {suggestions.map((q, i) => (
                <Button
                  key={i}
                  size="small"
                  variant="outlined"
                  onClick={() => handleSuggestionClick(q)}
                  disabled={isTyping}
                  sx={{
                    borderRadius: 4,
                    textTransform: "none",
                    fontSize: "0.75rem",
                    px: 1.5,
                    py: 0.5,
                  }}
                >
                  {q}
                </Button>
              ))}
            </Box>
          )}
          <Box
            component="form"
            onSubmit={handleSend}
            sx={{
              p: 2,
              borderTop: 1,
              borderColor: "divider",
              bgcolor: "background.paper",
              display: "flex",
              gap: 1,
              flexDirection: "column",
            }}
          >
            {showClarificationDropup && (
              <Box
                sx={{
                  border: 1,
                  borderColor: "divider",
                  borderRadius: 2,
                  p: 1.25,
                  bgcolor: "action.hover",
                }}
              >
                <Typography variant="caption" sx={{ display: "block", mb: 1, fontWeight: 600 }}>
                  Clarify your question
                </Typography>
                <FormGroup sx={{ mb: 1 }}>
                  {clarificationDropupOptions.map((option) => (
                    <FormControlLabel
                      key={option}
                      control={
                        <Checkbox
                          size="small"
                          checked={selectedClarifyOptions.includes(option)}
                          onChange={() => toggleClarifyOption(option)}
                        />
                      }
                      label={option}
                    />
                  ))}
                  <FormControlLabel
                    control={
                      <Checkbox
                        size="small"
                        checked={selectedClarifyOptions.includes("__other__")}
                        onChange={() => toggleClarifyOption("__other__")}
                      />
                    }
                    label="Other question"
                  />
                </FormGroup>
                {selectedClarifyOptions.includes("__other__") && (
                  <TextField
                    size="small"
                    placeholder="Type your specific follow-up question"
                    value={clarifyOtherText}
                    onChange={(e) => setClarifyOtherText(e.target.value)}
                    sx={{ mt: 1, width: "100%" }}
                  />
                )}
              </Box>
            )}

            <Box sx={{ display: "flex", gap: 1 }}>
              <TextField
                fullWidth
                size="small"
                placeholder={showClarificationDropup ? "Select clarification options, then press Send..." : "Type a message..."}
                value={inputValue}
                onChange={(e) => setInputValue(e.target.value)}
                variant="outlined"
                sx={{ flex: 1 }}
              />
              <IconButton
                onClick={toggleSpeechInput}
                color={isListening ? "error" : "default"}
                aria-label={isListening ? "Stop listening" : "Speech to text"}
                sx={{ flexShrink: 0 }}
              >
                {isListening ? <StopIcon /> : <MicIcon />}
              </IconButton>
              <Button
                type="submit"
                variant="contained"
                disabled={isTyping || (showClarificationDropup ? !canSubmitClarification : !inputValue.trim())}
                endIcon={!isCompactSend ? <SendIcon /> : null}
                sx={{ minWidth: isCompactSend ? 48 : 100, px: isCompactSend ? 1 : 2 }}
                aria-label="Send message"
              >
                {isCompactSend ? <SendIcon /> : "Send"}
              </Button>
            </Box>
          </Box>
        </Box>

        {!isRightDrawerBreakpoint && (
          <Box
            sx={{
              width: SIDEBAR_RIGHT_WIDTH,
              flexShrink: 0,
              borderLeft: 1,
              borderColor: "divider",
              bgcolor: "background.paper",
              display: "flex",
              flexDirection: "column",
              overflow: "hidden",
            }}
          >
            {rightSidebarContent}
          </Box>
        )}

        <Drawer
          anchor="right"
          open={faqDrawerOpen && isRightDrawerBreakpoint}
          onClose={() => setFaqDrawerOpen(false)}
          sx={{ "& .MuiDrawer-paper": { width: Math.min(SIDEBAR_RIGHT_WIDTH, 300), boxSizing: "border-box" } }}
        >
          <Box sx={{ height: "100%", display: "flex", flexDirection: "column", overflow: "hidden" }}>
            {rightSidebarContent}
          </Box>
        </Drawer>
      </Box>

      {ExtensionInstallModal}
      <Snackbar
        open={snack.open}
        autoHideDuration={3000}
        onClose={() => setSnack((s) => ({ ...s, open: false }))}
        message={snack.message}
        anchorOrigin={{ vertical: "bottom", horizontal: "center" }}
      />
    </Box>
  );
}
