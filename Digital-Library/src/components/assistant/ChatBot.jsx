'use client';

import { useState, useRef, useEffect, useCallback, useId } from 'react';
import Link from 'next/link';
import {
  X,
  Send,
  Bot,
  User,
  Minimize2,
  MessageCircle,
  Paperclip,
  FileText,
  Trash2,
  Square,
  FolderOpen,
  BookOpen,
  Sparkles,
  CheckCircle2,
  AlertCircle,
  Loader2,
  ChevronDown,
  ChevronUp,
} from 'lucide-react';

const ACCEPTED_EXTENSIONS = '.pdf,.docx,.txt,.pptx';
const MAX_UPLOAD_BYTES = 10 * 1024 * 1024;
const PROCESSING_STAGES = new Set([
  'uploaded',
  'extracting',
  'chunking',
  'embedding',
  'indexing',
]);

function createConversationId() {
  if (typeof crypto !== 'undefined' && typeof crypto.randomUUID === 'function') {
    return crypto.randomUUID();
  }
  return `conv-${Date.now()}-${Math.random().toString(36).slice(2, 8)}`;
}

function formatFileSize(bytes) {
  if (!bytes || bytes < 1024) return `${bytes || 0} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

function formatTime(dateValue) {
  const date = dateValue instanceof Date ? dateValue : new Date(dateValue);
  return date.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
}

const ChatBot = ({
  isOpen,
  onClose,
  onToggle,
  showFloatingButton = true,
  signedIn = false,
}) => {
  const fileInputId = useId();
  const [conversationId] = useState(createConversationId);
  const [mode, setMode] = useState('general');
  const [messages, setMessages] = useState([
    {
      id: 'welcome',
      text: "Hello! I'm Chitti, your AI study assistant. Ask general questions, switch to Digital Library for syllabus help, or upload PDF/DOCX/TXT/PPTX files to chat with your documents.",
      sender: 'bot',
      timestamp: new Date(),
      citations: [],
    },
  ]);
  const [inputMessage, setInputMessage] = useState('');
  const [isStreaming, setIsStreaming] = useState(false);
  const [isMinimized, setIsMinimized] = useState(false);
  const [isAuthenticated, setIsAuthenticated] = useState(signedIn);
  const [backendReady, setBackendReady] = useState(true);
  const [documents, setDocuments] = useState([]);
  const [selectedDocIds, setSelectedDocIds] = useState([]);
  const [maxDocs, setMaxDocs] = useState(5);
  const [showDocPanel, setShowDocPanel] = useState(false);
  const [uploadsInProgress, setUploadsInProgress] = useState([]);
  const [isDragging, setIsDragging] = useState(false);
  const [errorBanner, setErrorBanner] = useState('');
  const [statusAnnouncement, setStatusAnnouncement] = useState('');
  const [expandedCitations, setExpandedCitations] = useState({});
  const [confirmDeleteId, setConfirmDeleteId] = useState(null);

  const messagesEndRef = useRef(null);
  const inputRef = useRef(null);
  const fileInputRef = useRef(null);
  const abortControllerRef = useRef(null);
  const dragDepthRef = useRef(0);

  useEffect(() => {
    setIsAuthenticated(signedIn);
  }, [signedIn]);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages, isStreaming]);

  useEffect(() => {
    if (isOpen && !isMinimized) {
      inputRef.current?.focus();
    }
  }, [isOpen, isMinimized]);

  const fetchDocuments = useCallback(async () => {
    try {
      const resp = await fetch('/api/chitti/documents', { cache: 'no-store' });
      if (resp.status === 401) {
        setIsAuthenticated(false);
        return;
      }
      if (!resp.ok) return;
      const data = await resp.json();
      setDocuments(Array.isArray(data.documents) ? data.documents : []);
      if (typeof data.max_documents_per_conversation === 'number') {
        setMaxDocs(data.max_documents_per_conversation);
      }
    } catch {
      // Keep UI responsive if backend is temporarily unreachable
    }
  }, []);

  useEffect(() => {
    if (!isOpen) return;
    let active = true;

    async function checkStatus() {
      try {
        const resp = await fetch('/api/chitti/health', { cache: 'no-store' });
        if (!resp.ok || !active) return;
        const data = await resp.json();
        setIsAuthenticated(Boolean(data.authenticated));
        setBackendReady(Boolean(data.backendHealthy));
        if (data.authenticated) {
          fetchDocuments();
        }
      } catch {
        if (active) setBackendReady(false);
      }
    }

    checkStatus();
    return () => {
      active = false;
    };
  }, [isOpen, fetchDocuments]);

  // Poll documents that are still extracting/embedding/indexing
  useEffect(() => {
    if (!isOpen || !isAuthenticated) return;
    const pendingDocs = documents.filter((doc) => PROCESSING_STAGES.has(doc.status));
    if (pendingDocs.length === 0) return;

    const timer = setInterval(async () => {
      try {
        const updates = await Promise.all(
          pendingDocs.map(async (doc) => {
            const resp = await fetch(`/api/chitti/documents/${encodeURIComponent(doc.id)}`, {
              cache: 'no-store',
            });
            return resp.ok ? await resp.json() : null;
          }),
        );
        setDocuments((prev) =>
          prev.map((item) => {
            const fresh = updates.find((u) => u && u.id === item.id);
            if (fresh && fresh.status === 'ready' && item.status !== 'ready') {
              setStatusAnnouncement(`${fresh.filename} is indexed and ready.`);
            }
            return fresh || item;
          }),
        );
      } catch {
        // Ignore transient polling failures
      }
    }, 900);

    return () => clearInterval(timer);
  }, [documents, isOpen, isAuthenticated]);

  const toggleDocumentSelection = (docId) => {
    setErrorBanner('');
    setSelectedDocIds((prev) => {
      if (prev.includes(docId)) {
        return prev.filter((id) => id !== docId);
      }
      if (prev.length >= maxDocs) {
        setErrorBanner(`You can attach up to ${maxDocs} documents per conversation.`);
        return prev;
      }
      return [...prev, docId];
    });
  };

  const uploadSingleFile = (file) => {
    if (!isAuthenticated) {
      setErrorBanner('Please log in before uploading documents.');
      return;
    }
    if (file.size > MAX_UPLOAD_BYTES) {
      setErrorBanner(`"${file.name}" exceeds the 10 MB upload limit.`);
      return;
    }

    const tempId = `upload-${Date.now()}-${Math.random().toString(36).slice(2, 7)}`;
    setUploadsInProgress((prev) => [
      ...prev,
      { tempId, name: file.name, progress: 0 },
    ]);
    setErrorBanner('');
    setMode('documents');

    const formData = new FormData();
    formData.set('file', file, file.name);
    formData.set('conversation_id', conversationId);

    const xhr = new XMLHttpRequest();
    xhr.open('POST', '/api/chitti/documents/upload');

    xhr.upload.onprogress = (event) => {
      if (event.lengthComputable) {
        const pct = Math.round((event.loaded / event.total) * 100);
        setUploadsInProgress((prev) =>
          prev.map((item) =>
            item.tempId === tempId ? { ...item, progress: pct } : item,
          ),
        );
      }
    };

    xhr.onload = () => {
      setUploadsInProgress((prev) => prev.filter((item) => item.tempId !== tempId));
      let data = null;
      try {
        data = JSON.parse(xhr.responseText || '{}');
      } catch {
        data = null;
      }

      if (xhr.status >= 200 && xhr.status < 300 && data?.id) {
        setDocuments((prev) => {
          const filtered = prev.filter((d) => d.id !== data.id);
          return [data, ...filtered];
        });
        setSelectedDocIds((prev) => {
          if (prev.includes(data.id)) return prev;
          if (prev.length >= maxDocs) return prev;
          return [...prev, data.id];
        });
        setStatusAnnouncement(
          data.is_duplicate
            ? `${data.filename} was already indexed and attached.`
            : `${data.filename} uploaded and indexing started.`,
        );
      } else {
        const msg =
          data?.error?.message ||
          `Unable to upload "${file.name}". Check the file format and try again.`;
        setErrorBanner(msg);
      }
    };

    xhr.onerror = () => {
      setUploadsInProgress((prev) => prev.filter((item) => item.tempId !== tempId));
      setErrorBanner(`Network error while uploading "${file.name}".`);
    };

    xhr.send(formData);
  };

  const handleFilesSelected = (fileList) => {
    if (!fileList || fileList.length === 0) return;
    Array.from(fileList).forEach(uploadSingleFile);
  };

  const handleDeleteDocument = async (docId) => {
    setErrorBanner('');
    try {
      const resp = await fetch(`/api/chitti/documents/${encodeURIComponent(docId)}`, {
        method: 'DELETE',
      });
      if (!resp.ok) {
        const err = await resp.json().catch(() => ({}));
        setErrorBanner(err?.error?.message || 'Failed to delete document.');
        return;
      }
      setDocuments((prev) => prev.filter((d) => d.id !== docId));
      setSelectedDocIds((prev) => prev.filter((id) => id !== docId));
      setConfirmDeleteId(null);
      setStatusAnnouncement('Document permanently deleted.');
    } catch {
      setErrorBanner('Network error while deleting document.');
    }
  };

  const handleStopStreaming = () => {
    if (abortControllerRef.current) {
      abortControllerRef.current.abort();
      abortControllerRef.current = null;
    }
  };

  const handleSendMessage = async () => {
    const trimmed = inputMessage.trim();
    if (!trimmed || isStreaming) return;
    setErrorBanner('');

    const effectiveMode =
      selectedDocIds.length > 0 && mode === 'general' ? 'documents' : mode;

    if (effectiveMode === 'documents') {
      if (!isAuthenticated) {
        setErrorBanner('Log in to chat with uploaded documents.');
        return;
      }
      if (selectedDocIds.length === 0) {
        setErrorBanner('Attach or select at least one indexed document first.');
        return;
      }
      const unready = documents.filter(
        (d) => selectedDocIds.includes(d.id) && d.status !== 'ready',
      );
      if (unready.length > 0) {
        setErrorBanner(
          `Wait for "${unready[0].filename}" to finish indexing before asking questions.`,
        );
        return;
      }
    }

    const history = messages
      .filter((m) => m.id !== 'welcome' && m.text && !m.isError)
      .slice(-8)
      .map((m) => ({
        role: m.sender === 'user' ? 'user' : 'assistant',
        content: m.text.slice(0, 1800),
      }));

    const userMsg = {
      id: `user-${Date.now()}`,
      text: trimmed,
      sender: 'user',
      timestamp: new Date(),
    };
    const botMsgId = `bot-${Date.now() + 1}`;
    const placeholderBotMsg = {
      id: botMsgId,
      text: '',
      sender: 'bot',
      timestamp: new Date(),
      citations: [],
      isStreaming: true,
    };

    setMessages((prev) => [...prev, userMsg, placeholderBotMsg]);
    setInputMessage('');
    setIsStreaming(true);

    const controller = new AbortController();
    abortControllerRef.current = controller;

    let receivedDone = false;
    let receivedError = false;

    const updateBotMessage = (updater) => {
      setMessages((prev) =>
        prev.map((msg) => (msg.id === botMsgId ? updater(msg) : msg)),
      );
    };

    try {
      const response = await fetch('/api/chitti/chat/stream', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        signal: controller.signal,
        body: JSON.stringify({
          message: trimmed,
          mode: effectiveMode,
          document_ids: effectiveMode === 'documents' ? selectedDocIds : [],
          conversation_id: conversationId,
          history,
        }),
      });

      if (!response.ok || !response.body) {
        const errPayload = await response.json().catch(() => ({}));
        const errMessage =
          errPayload?.error?.message ||
          `Request failed (${response.status}). Please try again.`;
        updateBotMessage((m) => ({
          ...m,
          text: errMessage,
          isError: true,
          isStreaming: false,
        }));
        return;
      }

      const reader = response.body.getReader();
      const decoder = new TextDecoder();
      let buffer = '';

      const processBlock = (block) => {
        const lines = block.split('\n');
        let eventName = 'message';
        const dataLines = [];
        for (const line of lines) {
          if (line.startsWith('event:')) {
            eventName = line.slice(6).trim();
          } else if (line.startsWith('data:')) {
            dataLines.push(line.slice(5).trim());
          }
        }
        if (dataLines.length === 0) return;

        let parsed;
        try {
          parsed = JSON.parse(dataLines.join('\n'));
        } catch {
          return;
        }

        if (eventName === 'token' && typeof parsed?.text === 'string') {
          updateBotMessage((m) => ({ ...m, text: m.text + parsed.text }));
        } else if (eventName === 'citation' && Array.isArray(parsed?.citations)) {
          updateBotMessage((m) => ({ ...m, citations: parsed.citations }));
        } else if (eventName === 'done') {
          receivedDone = true;
          updateBotMessage((m) => ({ ...m, isStreaming: false }));
        } else if (eventName === 'error') {
          receivedError = true;
          const msg = parsed?.error?.message || 'Streaming failed.';
          updateBotMessage((m) => ({
            ...m,
            text: m.text ? `${m.text}\n\n[${msg}]` : msg,
            isError: !m.text,
            isStreaming: false,
          }));
        }
      };

      while (true) {
        const { done, value } = await reader.read();
        if (value) {
          buffer += decoder.decode(value, { stream: true }).replace(/\r\n/g, '\n');
          let sepIndex = buffer.indexOf('\n\n');
          while (sepIndex !== -1) {
            const block = buffer.slice(0, sepIndex).trim();
            buffer = buffer.slice(sepIndex + 2);
            if (block) processBlock(block);
            sepIndex = buffer.indexOf('\n\n');
          }
        }
        if (done) {
          const remainder = buffer.trim();
          if (remainder) processBlock(remainder);
          break;
        }
      }

      if (!receivedDone && !receivedError) {
        updateBotMessage((m) => ({
          ...m,
          text: m.text
            ? `${m.text}\n\n[Response ended unexpectedly before completion.]`
            : 'Connection closed before a response completed.',
          isError: !m.text,
          isStreaming: false,
        }));
      }
    } catch (error) {
      if (error?.name === 'AbortError') {
        updateBotMessage((m) => ({
          ...m,
          text: m.text ? `${m.text}\n\n[Generation stopped]` : '[Generation stopped]',
          isStreaming: false,
          wasCancelled: true,
        }));
      } else {
        updateBotMessage((m) => ({
          ...m,
          text: 'Unable to reach Chitti AI backend. Ensure the server is running.',
          isError: true,
          isStreaming: false,
        }));
      }
    } finally {
      abortControllerRef.current = null;
      setIsStreaming(false);
    }
  };

  const handleKeyDown = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSendMessage();
    }
  };

  const handleDragEnter = (e) => {
    e.preventDefault();
    e.stopPropagation();
    dragDepthRef.current += 1;
    if (e.dataTransfer?.types?.includes('Files')) {
      setIsDragging(true);
    }
  };

  const handleDragOver = (e) => {
    e.preventDefault();
    e.stopPropagation();
  };

  const handleDragLeave = (e) => {
    e.preventDefault();
    e.stopPropagation();
    dragDepthRef.current = Math.max(0, dragDepthRef.current - 1);
    if (dragDepthRef.current === 0) {
      setIsDragging(false);
    }
  };

  const handleDrop = (e) => {
    e.preventDefault();
    e.stopPropagation();
    dragDepthRef.current = 0;
    setIsDragging(false);
    if (e.dataTransfer?.files?.length) {
      handleFilesSelected(e.dataTransfer.files);
    }
  };

  const toggleCitationDetail = (key) => {
    setExpandedCitations((prev) => ({ ...prev, [key]: !prev[key] }));
  };

  const handleMinimize = () => {
    setIsMinimized(true);
    setTimeout(() => {
      onClose();
    }, 300);
  };

  const handleFloatingButtonClick = () => {
    if (onToggle) {
      onToggle();
    }
    setIsMinimized(false);
  };

  const selectedDocuments = documents.filter((d) => selectedDocIds.includes(d.id));

  return (
    <>
      {showFloatingButton && (
        <button
          type="button"
          className="chatbot-floating-btn"
          onClick={handleFloatingButtonClick}
          aria-label="Open Chitti AI Assistant"
          style={{
            display: isOpen ? 'none' : 'flex',
            position: 'fixed',
            bottom: '20px',
            right: '20px',
            zIndex: 2147483647,
            visibility: 'visible',
            opacity: 1,
          }}
        >
          <MessageCircle className="w-6 h-6" aria-hidden="true" />
        </button>
      )}

      {isOpen && (
        <div className={`chatbot-overlay ${isMinimized ? 'minimized' : ''}`}>
          <div
            className={`chatbot-container ${isMinimized ? 'minimized' : ''}`}
            role="dialog"
            aria-label="Chitti AI Assistant"
            onDragEnter={handleDragEnter}
            onDragOver={handleDragOver}
            onDragLeave={handleDragLeave}
            onDrop={handleDrop}
          >
            {isDragging && (
              <div className="chatbot-dropzone-overlay" aria-hidden="true">
                <FileText className="w-10 h-10" />
                <p>Drop PDF, DOCX, TXT, or PPTX files to upload</p>
              </div>
            )}

            {/* Header */}
            <div className="chatbot-header">
              <div className="chatbot-header-info">
                <div className="bot-avatar" aria-hidden="true">
                  <Bot className="w-6 h-6" />
                </div>
                <div className="bot-info">
                  <h3>Chitti AI Assistant</h3>
                  <span className={`bot-status ${backendReady ? '' : 'offline'}`}>
                    {backendReady ? 'Online' : 'Backend offline'}
                  </span>
                </div>
              </div>
              <div className="chatbot-controls">
                {isAuthenticated && (
                  <button
                    type="button"
                    className={`control-btn docs-toggle-btn ${showDocPanel ? 'active' : ''}`}
                    onClick={() => setShowDocPanel((v) => !v)}
                    aria-expanded={showDocPanel}
                    aria-label="Manage uploaded documents"
                  >
                    <FolderOpen className="w-4 h-4" aria-hidden="true" />
                    <span className="docs-count">{documents.length}</span>
                  </button>
                )}
                <button
                  type="button"
                  className="control-btn minimize-btn"
                  onClick={handleMinimize}
                  aria-label="Minimize chat"
                >
                  <Minimize2 className="w-4 h-4" aria-hidden="true" />
                </button>
                <button
                  type="button"
                  className="control-btn close-btn"
                  onClick={onClose}
                  aria-label="Close chat"
                >
                  <X className="w-4 h-4" aria-hidden="true" />
                </button>
              </div>
            </div>

            {!isMinimized && (
              <>
                {/* Mode Tabs */}
                <div className="chatbot-mode-bar">
                  <div className="chatbot-tablist" role="tablist" aria-label="Chat mode">
                    <button
                      type="button"
                      role="tab"
                      aria-selected={mode === 'general'}
                      className="chatbot-tab"
                      onClick={() => setMode('general')}
                    >
                      <Sparkles className="w-3.5 h-3.5" aria-hidden="true" />
                      <span>General</span>
                    </button>
                    <button
                      type="button"
                      role="tab"
                      aria-selected={mode === 'documents'}
                      className="chatbot-tab"
                      onClick={() => setMode('documents')}
                    >
                      <FileText className="w-3.5 h-3.5" aria-hidden="true" />
                      <span>
                        My Documents{selectedDocIds.length > 0 ? ` (${selectedDocIds.length})` : ''}
                      </span>
                    </button>
                    <button
                      type="button"
                      role="tab"
                      aria-selected={mode === 'library'}
                      className="chatbot-tab"
                      onClick={() => setMode('library')}
                    >
                      <BookOpen className="w-3.5 h-3.5" aria-hidden="true" />
                      <span>Digital Library</span>
                    </button>
                  </div>
                </div>

                {/* Live status announcement for screen readers */}
                <div className="visually-hidden" role="status" aria-live="polite">
                  {statusAnnouncement}
                </div>

                {/* Error Banner */}
                {errorBanner && (
                  <div className="chatbot-error-banner" role="alert">
                    <AlertCircle className="w-4 h-4 shrink-0" aria-hidden="true" />
                    <span>{errorBanner}</span>
                    <button
                      type="button"
                      className="banner-dismiss"
                      onClick={() => setErrorBanner('')}
                      aria-label="Dismiss error"
                    >
                      <X className="w-3.5 h-3.5" aria-hidden="true" />
                    </button>
                  </div>
                )}

                {/* Sign-in Prompt when Document mode selected while logged out */}
                {mode === 'documents' && !isAuthenticated && (
                  <div className="chatbot-auth-notice">
                    <span>Sign in to upload, manage, and chat with private documents.</span>
                    <Link href="/login?next=/" className="auth-cta-link">
                      Log in
                    </Link>
                  </div>
                )}

                {/* Document Management Drawer */}
                {showDocPanel && isAuthenticated && (
                  <section className="chatbot-doc-drawer" aria-label="Uploaded documents">
                    <div className="doc-drawer-header">
                      <span>
                        Your Documents ({selectedDocIds.length}/{maxDocs} selected)
                      </span>
                      <button
                        type="button"
                        className="doc-upload-inline-btn"
                        onClick={() => fileInputRef.current?.click()}
                      >
                        + Upload
                      </button>
                    </div>
                    {documents.length === 0 ? (
                      <p className="doc-drawer-empty">
                        No documents uploaded yet. Drop a PDF, DOCX, TXT, or PPTX file here.
                      </p>
                    ) : (
                      <ul className="doc-drawer-list">
                        {documents.map((doc) => {
                          const checked = selectedDocIds.includes(doc.id);
                          const isProcessing = PROCESSING_STAGES.has(doc.status);
                          return (
                            <li key={doc.id} className="doc-drawer-item">
                              <label className="doc-select-label">
                                <input
                                  type="checkbox"
                                  checked={checked}
                                  disabled={doc.status !== 'ready' && !checked}
                                  onChange={() => {
                                    toggleDocumentSelection(doc.id);
                                    if (!checked) setMode('documents');
                                  }}
                                />
                                <span className="doc-item-name" title={doc.filename}>
                                  {doc.filename}
                                </span>
                              </label>
                              <span className="doc-item-meta">
                                {doc.file_type.toUpperCase()} · {formatFileSize(doc.file_size_bytes)}
                                {doc.status === 'ready' && ` · ${doc.page_count} seg`}
                                {isProcessing && ` · ${doc.progress_percent}%`}
                                {doc.status === 'failed' && ' · Failed'}
                              </span>
                              {confirmDeleteId === doc.id ? (
                                <div className="doc-confirm-actions">
                                  <button
                                    type="button"
                                    className="doc-confirm-yes"
                                    onClick={() => handleDeleteDocument(doc.id)}
                                  >
                                    Delete
                                  </button>
                                  <button
                                    type="button"
                                    className="doc-confirm-no"
                                    onClick={() => setConfirmDeleteId(null)}
                                  >
                                    Cancel
                                  </button>
                                </div>
                              ) : (
                                <button
                                  type="button"
                                  className="doc-delete-btn"
                                  onClick={() => setConfirmDeleteId(doc.id)}
                                  aria-label={`Delete ${doc.filename}`}
                                >
                                  <Trash2 className="w-3.5 h-3.5" aria-hidden="true" />
                                </button>
                              )}
                            </li>
                          );
                        })}
                      </ul>
                    )}
                  </section>
                )}

                {/* Messages */}
                <div className="chatbot-messages">
                  {messages.map((message) => (
                    <div key={message.id} className={`message ${message.sender}`}>
                      <div className="message-avatar" aria-hidden="true">
                        {message.sender === 'bot' ? (
                          <Bot className="w-4 h-4" />
                        ) : (
                          <User className="w-4 h-4" />
                        )}
                      </div>
                      <div className="message-content">
                        <div
                          className={`message-text ${message.isError ? 'error' : ''}`}
                        >
                          {message.text ? (
                            message.text
                          ) : message.isStreaming ? (
                            <div className="typing-indicator inline-typing">
                              <span></span>
                              <span></span>
                              <span></span>
                            </div>
                          ) : null}
                        </div>

                        {/* Clickable Source Citations */}
                        {Array.isArray(message.citations) &&
                          message.citations.length > 0 && (
                            <div
                              className="message-citations"
                              aria-label="Source citations"
                            >
                              {message.citations.map((cit, idx) => {
                                const citKey = `${message.id}-${cit.chunk_id}-${idx}`;
                                const expanded = Boolean(expandedCitations[citKey]);
                                return (
                                  <div key={citKey} className="citation-item">
                                    <button
                                      type="button"
                                      className="citation-pill"
                                      aria-expanded={expanded}
                                      onClick={() => toggleCitationDetail(citKey)}
                                    >
                                      <span className="citation-tag">[S{idx + 1}]</span>
                                      <span className="citation-doc">
                                        {cit.document_name}
                                      </span>
                                      <span className="citation-loc">
                                        · {cit.locator_label}
                                      </span>
                                      {expanded ? (
                                        <ChevronUp className="w-3 h-3" aria-hidden="true" />
                                      ) : (
                                        <ChevronDown className="w-3 h-3" aria-hidden="true" />
                                      )}
                                    </button>
                                    {expanded && (
                                      <div className="citation-excerpt-card">
                                        <div className="citation-excerpt-header">
                                          <strong>{cit.document_name}</strong> ·{' '}
                                          {cit.locator_label}
                                        </div>
                                        <p className="citation-excerpt-text">
                                          “{cit.excerpt}”
                                        </p>
                                      </div>
                                    )}
                                  </div>
                                );
                              })}
                            </div>
                          )}

                        <div className="message-time">{formatTime(message.timestamp)}</div>
                      </div>
                    </div>
                  ))}
                  <div ref={messagesEndRef} />
                </div>

                {/* Upload & Attachment Previews */}
                {(uploadsInProgress.length > 0 || selectedDocuments.length > 0) && (
                  <div className="chatbot-attachments">
                    {uploadsInProgress.map((item) => (
                      <div key={item.tempId} className="attachment-progress-chip">
                        <div className="attachment-chip-top">
                          <Loader2 className="w-3.5 h-3.5 spin" aria-hidden="true" />
                          <span className="attachment-name">{item.name}</span>
                          <span className="attachment-pct">{item.progress}%</span>
                        </div>
                        <progress
                          className="chitti-progress"
                          max={100}
                          value={item.progress}
                          aria-label={`Uploading ${item.name}`}
                        />
                      </div>
                    ))}

                    {selectedDocuments.map((doc) => {
                      const isProcessing = PROCESSING_STAGES.has(doc.status);
                      return (
                        <div
                          key={doc.id}
                          className={`attachment-chip ${doc.status}`}
                        >
                          <div className="attachment-chip-main">
                            {doc.status === 'ready' && (
                              <CheckCircle2
                                className="w-3.5 h-3.5 status-ready-icon"
                                aria-hidden="true"
                              />
                            )}
                            {isProcessing && (
                              <Loader2 className="w-3.5 h-3.5 spin" aria-hidden="true" />
                            )}
                            {doc.status === 'failed' && (
                              <AlertCircle
                                className="w-3.5 h-3.5 status-failed-icon"
                                aria-hidden="true"
                              />
                            )}
                            <span className="attachment-name" title={doc.filename}>
                              {doc.filename}
                            </span>
                            <span className="attachment-badge">
                              {isProcessing
                                ? `${doc.progress_percent}%`
                                : doc.file_type.toUpperCase()}
                            </span>
                            <button
                              type="button"
                              className="attachment-remove-btn"
                              onClick={() => toggleDocumentSelection(doc.id)}
                              aria-label={`Detach ${doc.filename}`}
                            >
                              <X className="w-3.5 h-3.5" aria-hidden="true" />
                            </button>
                          </div>
                          {isProcessing && (
                            <progress
                              className="chitti-progress"
                              max={100}
                              value={doc.progress_percent}
                              aria-label={`Indexing ${doc.filename}`}
                            />
                          )}
                        </div>
                      );
                    })}
                  </div>
                )}

                {/* Input */}
                <div className="chatbot-input">
                  <div className="input-container">
                    <label htmlFor={fileInputId} className="visually-hidden">
                      Attach PDF, DOCX, TXT, or PPTX document
                    </label>
                    <input
                      id={fileInputId}
                      ref={fileInputRef}
                      type="file"
                      accept={ACCEPTED_EXTENSIONS}
                      multiple
                      className="visually-hidden"
                      onChange={(e) => {
                        handleFilesSelected(e.target.files);
                        e.target.value = '';
                      }}
                    />
                    <button
                      type="button"
                      className="attach-btn"
                      onClick={() => {
                        if (!isAuthenticated) {
                          setMode('documents');
                          setErrorBanner('Log in to attach and query documents.');
                          return;
                        }
                        fileInputRef.current?.click();
                      }}
                      aria-label="Attach document"
                    >
                      <Paperclip className="w-4 h-4" aria-hidden="true" />
                    </button>
                    <textarea
                      ref={inputRef}
                      value={inputMessage}
                      onChange={(e) => setInputMessage(e.target.value)}
                      onKeyDown={handleKeyDown}
                      placeholder={
                        mode === 'documents'
                          ? 'Ask a question about your attached documents...'
                          : mode === 'library'
                            ? 'Ask about JNTU syllabi, subjects, or exam topics...'
                            : 'Type your message...'
                      }
                      aria-label="Message Chitti AI"
                      className="message-input"
                      rows={1}
                    />
                    {isStreaming ? (
                      <button
                        type="button"
                        onClick={handleStopStreaming}
                        className="send-btn stop-btn"
                        aria-label="Stop generating response"
                      >
                        <Square className="w-4 h-4" aria-hidden="true" />
                      </button>
                    ) : (
                      <button
                        type="button"
                        onClick={handleSendMessage}
                        className="send-btn"
                        disabled={!inputMessage.trim()}
                        aria-label="Send message"
                      >
                        <Send className="w-4 h-4" aria-hidden="true" />
                      </button>
                    )}
                  </div>
                </div>
              </>
            )}
          </div>
        </div>
      )}
    </>
  );
};

export default ChatBot;
