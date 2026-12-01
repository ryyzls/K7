"use client";

import * as React from "react";
import { useEffect, useRef, useCallback, useState } from "react";
import { Link } from "react-router-dom";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import { motion, AnimatePresence } from "framer-motion";
import {
  Building2,
  MapPin,
  LocateFixed,
  Stethoscope,
  GitCompareArrows,
  Clock,
  Hospital,
  Phone,
  Search,
  HelpCircle,
  Command,
  SendIcon,
  LoaderIcon,
  XIcon,
  History,
  Plus,
  Minus,
  Maximize2,
  Minimize2,
  ChevronRight,
  Trash2,
} from "lucide-react";
import { cn } from "@/lib/utils";
import { formatChatDisplay } from "../../utils/chatDisplay";
import NaraRichResponse from "../NaraRichResponse";

function useAutoResizeTextarea({ minHeight, maxHeight }) {
  const textareaRef = useRef(null);

  const adjustHeight = useCallback(
    (reset) => {
      const textarea = textareaRef.current;
      if (!textarea) return;

      if (reset) {
        textarea.style.height = `${minHeight}px`;
        return;
      }

      textarea.style.height = `${minHeight}px`;
      const newHeight = Math.max(
        minHeight,
        Math.min(
          textarea.scrollHeight,
          maxHeight ?? Number.POSITIVE_INFINITY
        )
      );

      textarea.style.height = `${newHeight}px`;
    },
    [minHeight, maxHeight]
  );

  useEffect(() => {
    const textarea = textareaRef.current;
    if (textarea) {
      textarea.style.height = `${minHeight}px`;
    }
  }, [minHeight]);

  useEffect(() => {
    const handleResize = () => adjustHeight();
    window.addEventListener("resize", handleResize);
    return () => window.removeEventListener("resize", handleResize);
  }, [adjustHeight]);

  return { textareaRef, adjustHeight };
}

const Textarea = React.forwardRef(
  ({ className, containerClassName, showRing = true, ...props }, ref) => {
    const [isFocused, setIsFocused] = React.useState(false);

    return (
      <div className={cn("relative", containerClassName)}>
        <textarea
          className={cn(
            "flex min-h-[60px] w-full rounded-md border border-input bg-background px-3 py-2 text-sm",
            "transition-all duration-200 ease-in-out",
            "placeholder:text-muted-foreground",
            "disabled:cursor-not-allowed disabled:opacity-50",
            showRing ? "focus-visible:outline-none focus-visible:ring-0 focus-visible:ring-offset-0" : "",
            className
          )}
          ref={ref}
          onFocus={(e) => {
            setIsFocused(true);
            props.onFocus?.(e);
          }}
          onBlur={(e) => {
            setIsFocused(false);
            props.onBlur?.(e);
          }}
          {...props}
        />

        {showRing && isFocused && (
          <motion.span
            className="absolute inset-0 rounded-md pointer-events-none ring-2 ring-offset-0 ring-emerald-400/35"
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            transition={{ duration: 0.2 }}
          />
        )}

        {props.onChange && (
          <div
            className="absolute bottom-2 right-2 opacity-0 w-2 h-2 bg-emerald-500 rounded-full"
            style={{ animation: "none" }}
            id="textarea-ripple"
          />
        )}
      </div>
    );
  }
);
Textarea.displayName = "Textarea";

const COMMAND_ICONS = {
  "/cari": Building2,
  "/terdekat": MapPin,
  "/layanan": Stethoscope,
  "/fasilitas": Search,
  "/bandingkan": GitCompareArrows,
  "/jadwal": Clock,
  "/kontak": Phone,
  "/igd": Hospital,
  "/bantuan": HelpCircle,
};

const HERO_SUGGESTIONS = [
  {
    icon: Building2,
    label: "Cari Rumah Sakit",
    prefix: "/cari",
    prompt: "Cari rumah sakit di Medan",
  },
  {
    icon: MapPin,
    label: "RS Terdekat",
    prefix: "/terdekat",
    prompt: "Rumah sakit terdekat dari lokasi saya",
  },
  {
    icon: Stethoscope,
    label: "Layanan Medis",
    prefix: "/layanan",
    prompt: "Rumah sakit dengan layanan penyakit dalam di Medan",
  },
  {
    icon: GitCompareArrows,
    label: "Bandingkan RS",
    prefix: "/bandingkan",
    prompt: "Bandingkan RS Hermina Medan dengan Columbia Asia Medan",
  },
  {
    icon: Clock,
    label: "Jam Operasional",
    prefix: "/jadwal",
    prompt: "Jam operasional RSUP H. Adam Malik",
  },
  {
    icon: Hospital,
    label: "Cari IGD",
    prefix: "/igd",
    prompt: "Rumah sakit dengan IGD 24 jam",
  },
];

function extractHospitalBadges(hospital) {
  const badges = [];
  const facs = Array.isArray(hospital.fasilitas) ? hospital.fasilitas : [];
  const lays = Array.isArray(hospital.layanan) ? hospital.layanan : [];
  for (const item of [...facs, ...lays]) {
    if (!item) continue;
    const short = item.length > 20 ? item.split("(")[0].trim() : item;
    if (short && !badges.includes(short)) badges.push(short);
    if (badges.length >= 2) break;
  }
  return badges;
}

function MessageBubble({ message, onQuickReply, onMinimize }) {
  const isUser = message.role === "user";
  return (
    <div className={cn("flex gap-2.5", isUser ? "justify-end" : "justify-start items-start")}>
      {!isUser && (
        <span className="mt-0.5 flex h-7 w-7 shrink-0 items-center justify-center rounded-full border border-white/10 bg-white/[0.06] p-0.5">
          <img src="/images/cari-sehat-icon.png" alt="CariSehat" className="h-full w-full rounded-full object-contain" />
        </span>
      )}

      <div className={cn("max-w-[86%] space-y-2 min-w-0", isUser && "flex flex-col items-end")}>
        <div
          className={cn(
            "rounded-2xl px-3.5 py-2.5 text-[12.5px] leading-relaxed backdrop-blur-xl",
            isUser
              ? "rounded-br-md bg-white/[0.12] border border-white/[0.15] text-white/95"
              : message.emergency
                ? "rounded-bl-md border border-rose-400/40 bg-rose-950/60 text-rose-50"
                : "rounded-bl-md border border-white/[0.06] bg-white/[0.03] text-white/90"
          )}
        >
          {isUser ? (
            <p className="whitespace-pre-wrap">{message.text}</p>
          ) : (
            <div className="nara-21st-markdown">
              <ReactMarkdown
                remarkPlugins={[remarkGfm]}
                components={{
                  a: ({ href = "", children, ...props }) => {
                    if (href.startsWith("/")) {
                      const target = href.replace(/^\/rs\/([^/?#]+)/, "/rumah-sakit/$1");
                      return (
                        <Link to={target} onClick={onMinimize} {...props}>
                          {children}
                        </Link>
                      );
                    }
                    return (
                      <a href={href} target="_blank" rel="noopener noreferrer" {...props}>
                        {children}
                      </a>
                    );
                  },
                }}
              >
                {formatChatDisplay(message.text)}
              </ReactMarkdown>
            </div>
          )}
        </div>

        {message.hospitals?.length ? (
          <div className="w-full space-y-2">
            {message.hospitals.slice(0, 5).map((hospital) => {
              const badges = extractHospitalBadges(hospital);
              return (
                <Link
                  key={hospital.id}
                  to={`/rumah-sakit/${encodeURIComponent(hospital.id)}`}
                  onClick={onMinimize}
                  className="flex items-center gap-2.5 rounded-xl border border-white/[0.08] bg-white/[0.03] p-2.5 text-white/90 transition hover:border-white/[0.18] hover:bg-white/[0.06]"
                >
                  {hospital.foto ? (
                    <img
                      src={hospital.foto}
                      alt=""
                      loading="lazy"
                      className="h-12 w-14 shrink-0 rounded-lg object-cover border border-white/10"
                      onError={(e) => {
                        e.currentTarget.style.display = "none";
                      }}
                    />
                  ) : (
                    <span className="flex h-12 w-14 shrink-0 items-center justify-center rounded-lg border border-white/10 bg-white/[0.04] text-white/70">
                      <Hospital className="w-5 h-5" />
                    </span>
                  )}
                  <span className="min-w-0 flex-1">
                    <span className="line-clamp-1 block text-[12px] font-semibold text-white/95">
                      {hospital.nama}
                    </span>
                    <span className="mt-0.5 block text-[10.5px] text-white/50">
                      Kelas {hospital.kelas || "—"} • {hospital.kabkota || "Sumatera Utara"}
                    </span>
                    {badges.length > 0 && (
                      <span className="mt-1 flex flex-wrap gap-1">
                        {badges.map((b) => (
                          <span
                            key={b}
                            className="inline-block rounded-md border border-white/[0.08] bg-white/[0.04] px-2 py-0.5 text-[9.5px] font-medium text-white/75"
                          >
                            {b}
                          </span>
                        ))}
                      </span>
                    )}
                  </span>
                  <ChevronRight className="w-4 h-4 shrink-0 text-white/40" />
                </Link>
              );
            })}
          </div>
        ) : null}

        {message.quickReplies?.length ? (
          <div className="flex flex-wrap gap-1.5 pt-0.5">
            {message.quickReplies.slice(0, 5).map((reply) => (
              <button
                key={reply}
                type="button"
                onClick={() => onQuickReply(reply)}
                className="rounded-lg border border-white/[0.08] bg-white/[0.02] px-2.5 py-1 text-[11px] font-medium text-white/70 transition hover:bg-white/[0.06] hover:text-white/95"
              >
                {reply}
              </button>
            ))}
          </div>
        ) : null}
      </div>
    </div>
  );
}

export function AnimatedAIChat({ conversation, toast }) {
  const {
    open,
    expanded,
    setExpanded,
    messages,
    input,
    changeInput,
    loading,
    state,
    location,
    locating,
    bottomRef,
    inputRef,
    scrollRef,
    nearBottom,
    send,
    enableLocation,
    minimizeChat,
    closeChat,
    history,
    historyOpen,
    setHistoryOpen,
    newConversation,
    selectHistory,
    deleteConversation,
    comparison,
    toggleComparison,
    commands: matchedCommands,
    paletteIndex,
    chooseCommand,
    onInputKey,
  } = conversation;

  const [manualPaletteOpen, setManualPaletteOpen] = useState(false);
  const [mousePosition, setMousePosition] = useState({ x: 0, y: 0 });
  const [inputFocused, setInputFocused] = useState(false);
  const commandPaletteRef = useRef(null);

  const { textareaRef, adjustHeight } = useAutoResizeTextarea({
    minHeight: 60,
    maxHeight: 160,
  });

  // Sync textareaRef with conversation.inputRef
  const setRefs = useCallback(
    (el) => {
      textareaRef.current = el;
      inputRef.current = el;
    },
    [textareaRef, inputRef]
  );

  // Command items: show matched slash commands while typing '/', or all NARA_COMMANDS when toggled via button
  const allCommands = [
    ["/cari", "Cari Rumah Sakit", "Cari RS di "],
    ["/terdekat", "RS Terdekat", "RS terdekat"],
    ["/layanan", "Layanan Medis", "Cari RS dengan layanan "],
    ["/fasilitas", "Fasilitas", "Cari RS dengan fasilitas "],
    ["/bandingkan", "Bandingkan RS", "Bandingkan "],
    ["/jadwal", "Jam Operasional", "Jam operasional "],
    ["/kontak", "Kontak", "Nomor telepon "],
    ["/igd", "Cari IGD", "Cari IGD"],
    ["/bantuan", "Bantuan", "Bantuan"],
  ];

  const visibleCommands =
    matchedCommands.length > 0
      ? matchedCommands
      : manualPaletteOpen
        ? allCommands
        : [];
  const showCommandPalette = visibleCommands.length > 0;

  useEffect(() => {
    if (input.startsWith("/")) {
      setManualPaletteOpen(false);
    }
  }, [input]);

  useEffect(() => {
    adjustHeight(input === "");
  }, [input, adjustHeight]);

  useEffect(() => {
    const handleMouseMove = (e) => {
      setMousePosition({ x: e.clientX, y: e.clientY });
    };
    window.addEventListener("mousemove", handleMouseMove);
    return () => window.removeEventListener("mousemove", handleMouseMove);
  }, []);

  useEffect(() => {
    const handleClickOutside = (event) => {
      const target = event.target;
      const commandButton = document.querySelector("[data-command-button]");
      if (
        commandPaletteRef.current &&
        !commandPaletteRef.current.contains(target) &&
        !commandButton?.contains(target)
      ) {
        setManualPaletteOpen(false);
      }
    };
    document.addEventListener("mousedown", handleClickOutside);
    return () => document.removeEventListener("mousedown", handleClickOutside);
  }, []);

  const handleSelectCommand = (cmd) => {
    chooseCommand(cmd);
    setManualPaletteOpen(false);
  };

  if (!open) return null;

  return (
    <div className="fixed inset-0 z-[80] flex items-end justify-end bg-black/50 p-0 backdrop-blur-[2px] sm:pointer-events-none sm:bg-transparent sm:p-5 sm:backdrop-blur-0">
      <motion.section
        initial={{ opacity: 0, y: 18, scale: 0.98 }}
        animate={{ opacity: 1, y: 0, scale: 1 }}
        exit={{ opacity: 0, y: 18, scale: 0.98 }}
        transition={{ duration: 0.25, ease: "easeOut" }}
        className={cn(
          "nara-21st-panel pointer-events-auto relative flex flex-col overflow-hidden bg-gradient-to-b from-[#0b3d37] to-[#072622] text-white shadow-2xl border border-emerald-300/15",
          "h-[100dvh] w-full rounded-none sm:rounded-2xl sm:max-h-[calc(100dvh-40px)]",
          expanded
            ? "sm:h-[min(740px,calc(100dvh-40px))] sm:w-[min(980px,calc(100vw-40px))]"
            : "sm:h-[650px] sm:w-[440px]"
        )}
        role="dialog"
        aria-modal="false"
        aria-label="Asisten NARA"
        aria-labelledby="nara-chat-title"
      >
        {/* Ambient Glow Orbs — preserved directly from AnimatedAIChat */}
        <div className="pointer-events-none absolute inset-0 w-full h-full overflow-hidden">
          <div className="absolute top-0 left-1/4 w-96 h-96 bg-emerald-500/15 rounded-full mix-blend-normal filter blur-[128px] animate-pulse" />
          <div className="absolute bottom-0 right-1/4 w-96 h-96 bg-teal-500/15 rounded-full mix-blend-normal filter blur-[128px] animate-pulse delay-700" />
          <div className="absolute top-1/4 right-1/3 w-64 h-64 bg-cyan-500/10 rounded-full mix-blend-normal filter blur-[96px] animate-pulse delay-1000" />
        </div>

        {/* Header */}
        <header className="sticky top-0 relative z-20 flex items-center justify-between gap-3 border-b border-white/[0.08] bg-[#082c28]/90 px-4 py-3 backdrop-blur-xl shrink-0">
          <div className="flex items-center gap-2.5 min-w-0">
            <span className="relative flex h-8 w-8 shrink-0 items-center justify-center rounded-full border border-white/15 bg-white p-0.5">
              <img
                src="/images/cari-sehat-icon.png"
                alt="Logo CariSehat"
                className="h-full w-full rounded-full object-contain"
              />
              <span className="absolute -bottom-0.5 -right-0.5 h-2.5 w-2.5 rounded-full border-2 border-[#082c28] bg-emerald-400" />
            </span>
            <div className="min-w-0">
              <h2 id="nara-chat-title" className="text-sm font-semibold leading-none text-white/95 truncate">
                NARA
              </h2>
              <p className="mt-1 text-[11px] text-white/45 truncate">
                Asisten pencarian rumah sakit
              </p>
            </div>
          </div>

          <div className="flex items-center gap-1 shrink-0">
            <button
              type="button"
              onClick={() => setHistoryOpen((v) => !v)}
              className={cn(
                "flex h-7 w-7 items-center justify-center rounded-lg text-white/50 transition hover:bg-white/[0.06] hover:text-white/90",
                historyOpen && "bg-white/10 text-white"
              )}
              title="Riwayat percakapan"
              aria-label="Riwayat percakapan"
            >
              <History className="w-3.5 h-3.5" />
            </button>
            <button
              type="button"
              disabled={loading}
              onClick={newConversation}
              className="flex h-7 w-7 items-center justify-center rounded-lg text-white/50 transition hover:bg-white/[0.06] hover:text-white/90 disabled:opacity-40"
              title="Percakapan baru"
              aria-label="Percakapan baru"
            >
              <Plus className="w-3.5 h-3.5" />
            </button>
            <button
              type="button"
              onClick={minimizeChat}
              className="flex h-7 w-7 items-center justify-center rounded-lg text-white/50 transition hover:bg-white/[0.06] hover:text-white/90"
              title="Perkecil"
              aria-label="Minimalkan NARA"
            >
              <Minus className="w-3.5 h-3.5" />
            </button>
            <button
              type="button"
              onClick={() => setExpanded((v) => !v)}
              className="hidden sm:flex h-7 w-7 items-center justify-center rounded-lg text-white/50 transition hover:bg-white/[0.06] hover:text-white/90"
              title={expanded ? "Ukuran standar" : "Perbesar panel"}
              aria-label={expanded ? "Perkecil chat" : "Perbesar chat"}
            >
              {expanded ? <Minimize2 className="w-3.5 h-3.5" /> : <Maximize2 className="w-3.5 h-3.5" />}
            </button>
            <button
              type="button"
              onClick={closeChat}
              className="flex h-7 w-7 items-center justify-center rounded-lg text-white/50 transition hover:bg-white/[0.06] hover:text-white/90"
              title="Tutup"
              aria-label="Tutup asisten"
            >
              <XIcon className="w-3.5 h-3.5" />
            </button>
          </div>
        </header>

        {/* History Drawer */}
        <AnimatePresence>
          {historyOpen && (
            <motion.nav
              initial={{ opacity: 0, height: 0 }}
              animate={{ opacity: 1, height: "auto" }}
              exit={{ opacity: 0, height: 0 }}
              className="relative z-20 border-b border-white/[0.06] bg-black/80 px-4 py-3 text-xs backdrop-blur-xl max-h-52 overflow-y-auto"
              aria-label="Daftar percakapan"
            >
              <div className="flex items-center justify-between text-white/45 mb-2">
                <span>Riwayat percakapan (sesi halaman ini)</span>
                <button
                  type="button"
                  disabled={loading}
                  onClick={() => deleteConversation()}
                  className="inline-flex items-center gap-1 text-rose-300/80 hover:text-rose-200 disabled:opacity-40"
                >
                  <Trash2 className="w-3 h-3" />
                  <span>Hapus aktif</span>
                </button>
              </div>
              {history.length === 0 ? (
                <p className="text-white/35">Belum ada riwayat tersimpan.</p>
              ) : (
                <div className="space-y-1">
                  {history.map((h) => (
                    <div key={h.id} className="flex items-center justify-between gap-2 rounded-lg px-2 py-1.5 hover:bg-white/[0.05]">
                      <button
                        type="button"
                        disabled={loading}
                        onClick={() => selectHistory(h)}
                        className="flex-1 text-left text-white/80 truncate"
                      >
                        {h.title}
                      </button>
                      <button
                        type="button"
                        disabled={loading}
                        aria-label={`Hapus ${h.title}`}
                        onClick={() => deleteConversation(h.id)}
                        className="text-white/40 hover:text-white"
                      >
                        <XIcon className="w-3.5 h-3.5" />
                      </button>
                    </div>
                  ))}
                </div>
              )}
            </motion.nav>
          )}
        </AnimatePresence>

        {/* Scrollable Body */}
        <div
          ref={scrollRef}
          onScroll={(e) => {
            const el = e.currentTarget;
            nearBottom.current = el.scrollHeight - el.scrollTop - el.clientHeight < 90;
          }}
          className="relative z-10 flex-1 overflow-y-auto px-4 py-5 space-y-4 min-h-0"
        >
          {!messages.length ? (
            <motion.div
              className="flex flex-col items-center justify-center min-h-full py-4 space-y-8"
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.6, ease: "easeOut" }}
            >
              <div className="text-center space-y-3">
                <motion.div
                  initial={{ opacity: 0, y: 10 }}
                  animate={{ opacity: 1, y: 0 }}
                  transition={{ delay: 0.2, duration: 0.5 }}
                  className="inline-block"
                >
                  <h3 className="text-2xl sm:text-3xl font-medium tracking-tight bg-clip-text text-transparent bg-gradient-to-r from-white/90 to-white/40 pb-1">
                    Apa yang bisa NARA bantu?
                  </h3>
                  <motion.div
                    className="h-px bg-gradient-to-r from-transparent via-white/20 to-transparent"
                    initial={{ width: 0, opacity: 0 }}
                    animate={{ width: "100%", opacity: 1 }}
                    transition={{ delay: 0.5, duration: 0.8 }}
                  />
                </motion.div>
                <motion.p
                  className="text-sm text-white/40"
                  initial={{ opacity: 0 }}
                  animate={{ opacity: 1 }}
                  transition={{ delay: 0.3 }}
                >
                  Ketik perintah atau tanyakan informasi rumah sakit
                </motion.p>
              </div>

              <div className="flex flex-wrap items-center justify-center gap-2 max-w-md">
                {HERO_SUGGESTIONS.map((item, index) => {
                  const Icon = item.icon;
                  return (
                    <motion.button
                      key={item.prefix}
                      type="button"
                      onClick={() => send(item.prompt)}
                      className="flex items-center gap-2 px-3 py-2 bg-white/[0.02] hover:bg-white/[0.05] rounded-lg text-xs sm:text-sm text-white/60 hover:text-white/90 transition-all relative group"
                      initial={{ opacity: 0, y: 10 }}
                      animate={{ opacity: 1, y: 0 }}
                      transition={{ delay: index * 0.08 }}
                    >
                      <Icon className="w-4 h-4" />
                      <span>{item.label}</span>
                      <motion.div
                        className="absolute inset-0 border border-white/[0.05] rounded-lg pointer-events-none"
                        initial={false}
                        animate={{
                          opacity: [0, 1],
                          scale: [0.98, 1],
                        }}
                        transition={{ duration: 0.3, ease: "easeOut" }}
                      />
                    </motion.button>
                  );
                })}
              </div>
            </motion.div>
          ) : (
            <div className="space-y-4">
              {messages.map((message) => (
                <div key={message.id}>
                  <MessageBubble
                    message={message}
                    onQuickReply={send}
                    onMinimize={minimizeChat}
                  />
                  <NaraRichResponse
                    message={message}
                    send={send}
                    toggleComparison={toggleComparison}
                    loading={loading}
                    toast={toast}
                  />
                </div>
              ))}
            </div>
          )}

          {/* Typing indicator — preserved directly from AnimatedAIChat */}
          <AnimatePresence>
            {loading && (
              <motion.div
                role="status"
                className="inline-flex items-center gap-3 backdrop-blur-2xl bg-white/[0.02] rounded-full px-4 py-2 shadow-lg border border-white/[0.05]"
                initial={{ opacity: 0, y: 12 }}
                animate={{ opacity: 1, y: 0 }}
                exit={{ opacity: 0, y: 12 }}
              >
                <div className="w-7 h-7 rounded-full bg-white/[0.05] flex items-center justify-center p-0.5">
                  <img
                    src="/images/cari-sehat-icon.png"
                    alt=""
                    className="h-full w-full rounded-full object-contain"
                  />
                </div>
                <div className="flex items-center gap-2 text-xs text-white/70">
                  <span>Mencari</span>
                  <TypingDots />
                </div>
              </motion.div>
            )}
          </AnimatePresence>

          <div ref={bottomRef} />
        </div>

        {/* Active Filters & Comparison Chips */}
        {(state?.active_filters?.length > 0 || comparison.length > 0) && (
          <div className="relative z-20 flex flex-wrap gap-1.5 px-4 pb-2 pt-1 max-h-20 overflow-y-auto">
            {(state?.active_filters || []).map((f) => (
              <button
                key={f.id}
                type="button"
                disabled={loading}
                onClick={() => send(`Hapus ${f.field === "class" ? "kelas " + f.value : f.label}`)}
                className="inline-flex items-center gap-1 rounded-lg border border-white/[0.08] bg-white/[0.03] px-2.5 py-1 text-[11px] text-white/75 transition hover:bg-white/[0.08]"
              >
                <span>{f.label}</span>
                <XIcon className="w-3 h-3 text-white/45" />
              </button>
            ))}
            {comparison.map((h) => (
              <button
                key={h.id}
                type="button"
                onClick={() => toggleComparison(h)}
                className="inline-flex items-center gap-1 rounded-lg border border-violet-400/30 bg-violet-500/10 px-2.5 py-1 text-[11px] text-white/85"
              >
                <span className="max-w-[140px] truncate">{h.nama}</span>
                <XIcon className="w-3 h-3 text-white/50" />
              </button>
            ))}
            {comparison.length > 0 && (
              <button
                type="button"
                disabled={loading || comparison.length < 2}
                onClick={() => send(`Bandingkan ${comparison.map((h) => h.id).join(" ")}`)}
                className="rounded-lg bg-white text-[#0A0A0B] px-2.5 py-1 text-[11px] font-medium disabled:opacity-40"
              >
                Bandingkan {comparison.length} RS
              </button>
            )}
          </div>
        )}

        {/* Composer Card — preserved directly from AnimatedAIChat */}
        <div className="relative z-20 p-3 pt-1 shrink-0">
          <motion.div
            className="relative backdrop-blur-2xl bg-white/[0.02] rounded-2xl border border-white/[0.05] shadow-2xl"
            initial={{ scale: 0.98 }}
            animate={{ scale: 1 }}
            transition={{ delay: 0.05 }}
          >
            <AnimatePresence>
              {showCommandPalette && (
                <motion.div
                  ref={commandPaletteRef}
                  className="absolute left-3 right-3 bottom-full mb-2 backdrop-blur-xl bg-black/90 rounded-lg z-50 shadow-lg border border-white/10 overflow-hidden"
                  initial={{ opacity: 0, y: 5 }}
                  animate={{ opacity: 1, y: 0 }}
                  exit={{ opacity: 0, y: 5 }}
                  transition={{ duration: 0.15 }}
                >
                  <div className="py-1 bg-black/95 max-h-60 overflow-y-auto">
                    {visibleCommands.map((cmd, index) => {
                      const Icon = COMMAND_ICONS[cmd[0]] || Search;
                      return (
                        <motion.div
                          key={cmd[0]}
                          className={cn(
                            "flex items-center gap-2 px-3 py-2 text-xs transition-colors cursor-pointer",
                            paletteIndex === index
                              ? "bg-white/10 text-white"
                              : "text-white/70 hover:bg-white/5"
                          )}
                          onClick={() => handleSelectCommand(cmd)}
                          initial={{ opacity: 0 }}
                          animate={{ opacity: 1 }}
                          transition={{ delay: index * 0.02 }}
                        >
                          <div className="w-5 h-5 flex items-center justify-center text-white/60">
                            <Icon className="w-4 h-4" />
                          </div>
                          <div className="font-medium">{cmd[1]}</div>
                          <div className="text-white/40 text-xs ml-1">{cmd[0]}</div>
                        </motion.div>
                      );
                    })}
                  </div>
                </motion.div>
              )}
            </AnimatePresence>

            <form
              onSubmit={(e) => {
                e.preventDefault();
                send(input);
              }}
            >
              <div className="p-2.5 pb-1">
                <Textarea
                  ref={setRefs}
                  value={input}
                  maxLength={4000}
                  onChange={(e) => {
                    changeInput(e.target.value);
                    adjustHeight();
                  }}
                  onKeyDown={onInputKey}
                  onFocus={() => setInputFocused(true)}
                  onBlur={() => setInputFocused(false)}
                  placeholder="Tanyakan rumah sakit atau layanan medis..."
                  aria-label="Pesan untuk NARA"
                  containerClassName="w-full"
                  className={cn(
                    "w-full px-3 py-2",
                    "resize-none",
                    "bg-transparent",
                    "border-none",
                    "text-white/90 text-sm",
                    "focus:outline-none",
                    "placeholder:text-white/25",
                    "min-h-[60px]"
                  )}
                  style={{ overflowY: "auto" }}
                  showRing={false}
                />
              </div>

              <div className="px-3 py-2.5 border-t border-white/[0.05] flex items-center justify-between gap-4">
                <div className="flex items-center gap-2">
                  <motion.button
                    type="button"
                    onClick={enableLocation}
                    disabled={loading || locating}
                    whileTap={{ scale: 0.94 }}
                    title={location ? "Lokasi GPS aktif" : "Aktifkan lokasi untuk mencari RS terdekat"}
                    aria-label="Lokasi"
                    className={cn(
                      "p-2 rounded-lg transition-colors relative group",
                      location
                        ? "bg-white/10 text-emerald-300"
                        : "text-white/40 hover:text-white/90"
                    )}
                  >
                    {location ? (
                      <LocateFixed className="w-4 h-4" />
                    ) : (
                      <MapPin className={cn("w-4 h-4", locating && "animate-pulse")} />
                    )}
                    <motion.span
                      className="absolute inset-0 bg-white/[0.05] rounded-lg opacity-0 group-hover:opacity-100 transition-opacity"
                    />
                  </motion.button>

                  <motion.button
                    type="button"
                    data-command-button
                    onClick={(e) => {
                      e.stopPropagation();
                      setManualPaletteOpen((prev) => !prev);
                    }}
                    whileTap={{ scale: 0.94 }}
                    title="Daftar perintah (/)"
                    aria-label="Daftar perintah"
                    className={cn(
                      "p-2 text-white/40 hover:text-white/90 rounded-lg transition-colors relative group",
                      showCommandPalette && "bg-white/10 text-white/90"
                    )}
                  >
                    <Command className="w-4 h-4" />
                    <motion.span
                      className="absolute inset-0 bg-white/[0.05] rounded-lg opacity-0 group-hover:opacity-100 transition-opacity"
                    />
                  </motion.button>
                </div>

                <motion.button
                  type="submit"
                  whileHover={{ scale: 1.01 }}
                  whileTap={{ scale: 0.98 }}
                  disabled={loading || !input.trim()}
                  aria-label="Kirim pesan"
                  className={cn(
                    "px-4 py-2 rounded-lg text-sm font-medium transition-all",
                    "flex items-center gap-2",
                    input.trim()
                      ? "bg-white text-[#082c28] shadow-lg shadow-white/10"
                      : "bg-white/[0.05] text-white/40"
                  )}
                >
                  {loading ? (
                    <LoaderIcon className="w-4 h-4 animate-[spin_2s_linear_infinite]" />
                  ) : (
                    <SendIcon className="w-4 h-4" />
                  )}
                  <span>Kirim</span>
                </motion.button>
              </div>
            </form>
          </motion.div>
        </div>

        {/* Mouse Tracking Ambient Glow — preserved directly from AnimatedAIChat */}
        {inputFocused && (
          <motion.div
            className="fixed w-[50rem] h-[50rem] rounded-full pointer-events-none z-0 opacity-[0.03] bg-gradient-to-r from-emerald-500 via-teal-500 to-cyan-500 blur-[96px]"
            animate={{
              x: mousePosition.x - 400,
              y: mousePosition.y - 400,
            }}
            transition={{
              type: "spring",
              damping: 25,
              stiffness: 150,
              mass: 0.5,
            }}
          />
        )}
      </motion.section>
    </div>
  );
}

function TypingDots() {
  return (
    <div className="flex items-center ml-1">
      {[1, 2, 3].map((dot) => (
        <motion.div
          key={dot}
          className="w-1.5 h-1.5 bg-white/90 rounded-full mx-0.5"
          initial={{ opacity: 0.3 }}
          animate={{
            opacity: [0.3, 0.9, 0.3],
            scale: [0.85, 1.1, 0.85],
          }}
          transition={{
            duration: 1.2,
            repeat: Infinity,
            delay: dot * 0.15,
            ease: "easeInOut",
          }}
          style={{
            boxShadow: "0 0 4px rgba(255, 255, 255, 0.3)",
          }}
        />
      ))}
    </div>
  );
}

const rippleKeyframes = `
@keyframes ripple {
  0% { transform: scale(0.5); opacity: 0.6; }
  100% { transform: scale(2); opacity: 0; }
}
`;

if (typeof document !== "undefined") {
  const existing = document.getElementById("nara-21st-ripple-style");
  if (!existing) {
    const style = document.createElement("style");
    style.id = "nara-21st-ripple-style";
    style.innerHTML = rippleKeyframes;
    document.head.appendChild(style);
  }
}
