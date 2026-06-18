"use client";

import { useEffect, useState, useRef, Suspense } from "react";
import { useSearchParams } from "next/navigation";
import { motion } from "framer-motion";
import { Viewer, Worker } from "@react-pdf-viewer/core";
import { defaultLayoutPlugin } from "@react-pdf-viewer/default-layout";
import "@react-pdf-viewer/core/lib/styles/index.css";
import "@react-pdf-viewer/default-layout/lib/styles/index.css";
import { Send, Bot, User, Loader2, FileText, AlertCircle, RefreshCw } from "lucide-react";
import { documentsAPI, chatAPI } from "@/lib/api";
import VoiceInput from "@/components/app/VoiceInput";

interface Message {
  id: string;
  role: 'user' | 'assistant';
  content: string;
  source_pages?: number[];
  is_complete?: boolean;
}

export default function ChatPage() {
  return (
    <Suspense fallback={<div className="flex items-center justify-center h-screen"><Loader2 className="w-8 h-8 animate-spin text-primary" /></div>}>
      <ChatPageInner />
    </Suspense>
  );
}

function ChatPageInner() {
  const searchParams = useSearchParams();
  const documentId = searchParams.get("document_id");
  
  const [document, setDocument] = useState<any>(null);
  const [messages, setMessages] = useState<Message[]>([]);
  const [input, setInput] = useState("");
  const [isStreaming, setIsStreaming] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [sessionId, setSessionId] = useState<string | null>(null);
  
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const defaultLayoutPluginInstance = defaultLayoutPlugin();

  useEffect(() => {
    if (documentId) {
      loadDocument(documentId);
      loadChatHistory(documentId);
    }
  }, [documentId]);

  useEffect(() => {
    scrollToBottom();
  }, [messages, isStreaming]);

  const loadDocument = async (id: string) => {
    try {
      const res = await documentsAPI.get(id);
      setDocument(res.data);
    } catch (err: any) {
      setError(err.response?.data?.error || "Failed to load document.");
    }
  };

  const loadChatHistory = async (docId: string) => {
    try {
      const res = await chatAPI.listSessions(docId);
      if (res.data && res.data.length > 0) {
        // Load the most recent session
        const sessId = res.data[0].id;
        setSessionId(sessId);
        const sessionRes = await chatAPI.getSession(sessId);
        setMessages(sessionRes.data.messages || []);
      } else {
        setSessionId(null);
        setMessages([]);
      }
    } catch (err) {
      console.error("Failed to load chat history:", err);
      setSessionId(null);
      setMessages([]);
    }
  };

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  };

  const streamResponse = async (userMessage: string, assistantMsgIndex: number) => {
    try {
      const token = localStorage.getItem("access_token");
      
      const response = await fetch(chatAPI.streamUrl(documentId!), {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${token}`
        },
        body: JSON.stringify({ 
          message: userMessage,
          session_id: sessionId || undefined
        })
      });

      if (!response.ok) {
        const errorData = await response.json();
        throw new Error(errorData.error || 'Failed to connect to chat stream.');
      }

      const reader = response.body?.getReader();
      const decoder = new TextDecoder();

      if (!reader) throw new Error("No reader available");

      while (true) {
        const { done, value } = await reader.read();
        if (done) break;

        const chunk = decoder.decode(value, { stream: true });
        const lines = chunk.split('\n\n');

        for (const line of lines) {
          if (!line.startsWith('data: ')) continue;
          
          try {
            const data = JSON.parse(line.slice(6));
            
            if (data.type === 'sources') {
              setMessages(prev => {
                const newMsgs = [...prev];
                if (newMsgs[assistantMsgIndex]) {
                  newMsgs[assistantMsgIndex] = {
                    ...newMsgs[assistantMsgIndex],
                    source_pages: data.pages
                  };
                }
                return newMsgs;
              });
            } else if (data.type === 'token') {
              setMessages(prev => {
                const newMsgs = [...prev];
                if (newMsgs[assistantMsgIndex]) {
                  newMsgs[assistantMsgIndex] = {
                    ...newMsgs[assistantMsgIndex],
                    content: newMsgs[assistantMsgIndex].content + data.content
                  };
                }
                return newMsgs;
              });
            } else if (data.type === 'done') {
              if (data.session_id) {
                setSessionId(data.session_id);
              }
            } else if (data.type === 'error') {
              setError(data.content);
              setMessages(prev => {
                const newMsgs = [...prev];
                if (newMsgs[assistantMsgIndex]) {
                  newMsgs[assistantMsgIndex] = {
                    ...newMsgs[assistantMsgIndex],
                    is_complete: false
                  };
                }
                return newMsgs;
              });
              break;
            }
          } catch (e) {
            console.error("Error parsing stream chunk:", e);
          }
        }
      }
    } catch (err: any) {
      setError(err.message || "An error occurred during chat.");
      setMessages(prev => {
        const newMsgs = [...prev];
        if (newMsgs[assistantMsgIndex]) {
          newMsgs[assistantMsgIndex] = {
            ...newMsgs[assistantMsgIndex],
            is_complete: false
          };
        }
        return newMsgs;
      });
    } finally {
      setIsStreaming(false);
    }
  };

  const handleSend = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!input.trim() || !documentId || isStreaming) return;

    const userMessage = input.trim();
    setInput("");
    setError(null);
    setIsStreaming(true);

    // Optimistically add user message and empty assistant response
    const tempId = Date.now().toString();
    const newAstMsgIndex = messages.length + 1;
    
    setMessages(prev => [
      ...prev, 
      { id: `user-${tempId}`, role: 'user', content: userMessage },
      { id: `ast-${tempId}`, role: 'assistant', content: '', source_pages: [] }
    ]);

    await streamResponse(userMessage, newAstMsgIndex);
  };

  const handleRetry = async (idx: number) => {
    if (isStreaming || !documentId) return;

    const userMsg = messages[idx - 1];
    if (!userMsg || userMsg.role !== 'user') return;

    setError(null);
    setIsStreaming(true);

    // Reset the assistant message at idx
    setMessages(prev => {
      const newMsgs = [...prev];
      newMsgs[idx] = {
        ...newMsgs[idx],
        content: '',
        source_pages: [],
        is_complete: undefined
      };
      return newMsgs;
    });

    await streamResponse(userMsg.content, idx);
  };

  const jumpToPage = (pageNumber: number) => {
    // If the PDF viewer plugin is accessible, we could jump to the page.
    // For now, this is a placeholder or you can implement the hook for defaultLayoutPlugin.
    console.log("Jumping to page", pageNumber);
    alert(`Source cited from Page ${pageNumber}. PDF will scroll to this page in full version.`);
  };

  if (!documentId) {
    return (
      <div className="flex flex-col items-center justify-center h-[calc(100vh-4rem)] p-6">
        <FileText className="w-16 h-16 text-border mb-4" />
        <h2 className="text-2xl font-bold mb-2">No Document Selected</h2>
        <p className="text-text-muted mb-6">Please select a document from your library to start chatting.</p>
        <button onClick={() => window.location.href = '/app'} className="bg-primary px-6 py-2 rounded-lg text-white font-medium">
          Go to Documents
        </button>
      </div>
    );
  }

  return (
    <div className="flex flex-col md:flex-row h-[calc(100vh-3.5rem)] md:h-screen">
      
      {/* Left Pane: PDF Viewer */}
      <div className="hidden md:flex w-1/2 border-r border-border bg-surface flex-col">
        <div className="p-4 border-b border-border flex items-center justify-between bg-surface-2">
          <div className="flex items-center gap-2 overflow-hidden">
            <FileText className="w-5 h-5 text-primary flex-shrink-0" />
            <span className="font-medium truncate text-sm">{document?.title || 'Loading document...'}</span>
          </div>
        </div>
        <div className="flex-1 overflow-hidden relative bg-gray-100">
          {document?.file ? (
            <Worker workerUrl={`https://unpkg.com/pdfjs-dist@3.11.174/build/pdf.worker.min.js`}>
              <Viewer
                fileUrl={document.file.startsWith('http') ? document.file : `${process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000'}${document.file}`}
                plugins={[defaultLayoutPluginInstance]}
                theme="dark"
              />
            </Worker>
          ) : (
            <div className="absolute inset-0 flex items-center justify-center">
              <Loader2 className="w-8 h-8 text-primary animate-spin" />
            </div>
          )}
        </div>
      </div>

      {/* Right Pane: Chat */}
      <div className="flex-1 flex flex-col bg-background relative h-full">
        <div className="md:hidden p-3 border-b border-border bg-surface flex items-center gap-2">
          <FileText className="w-4 h-4 text-primary" />
          <span className="font-medium text-sm truncate">{document?.title || 'Chat'}</span>
        </div>

        <div className="flex-1 overflow-y-auto p-4 md:p-6 space-y-6 pb-24">
          {messages.length === 0 ? (
            <div className="h-full flex flex-col items-center justify-center text-center opacity-60">
              <Bot className="w-12 h-12 mb-4 text-primary" />
              <h3 className="text-lg font-medium mb-2">DocuChat AI is ready</h3>
              <p className="text-sm max-w-sm">Ask any question about this document. I&apos;ll read through it and provide cited answers.</p>
            </div>
          ) : (
            messages.map((msg, idx) => (
              <motion.div
                key={msg.id}
                initial={{ opacity: 0, y: 10 }}
                animate={{ opacity: 1, y: 0 }}
                className={`flex gap-4 ${msg.role === 'user' ? 'flex-row-reverse' : 'flex-row'}`}
              >
                <div className={`w-8 h-8 rounded-full flex items-center justify-center flex-shrink-0 ${
                  msg.role === 'user' ? 'bg-primary' : 'bg-surface-2 border border-border'
                }`}>
                  {msg.role === 'user' ? <User className="w-4 h-4 text-white" /> : <Bot className="w-4 h-4 text-primary" />}
                </div>
                
                <div className={`flex flex-col gap-1 max-w-[80%] ${msg.role === 'user' ? 'items-end' : 'items-start'}`}>
                  <div className={`px-4 py-2.5 rounded-2xl ${
                    msg.role === 'user' 
                      ? 'bg-primary text-white rounded-tr-sm' 
                      : 'bg-surface border border-border text-text rounded-tl-sm'
                  }`}>
                    <div className="whitespace-pre-wrap text-sm leading-relaxed">
                      {msg.content || (isStreaming && idx === messages.length - 1 ? <span className="streaming-cursor"></span> : "...")}
                    </div>
                  </div>
                  
                  {/* Source Citations */}
                  {msg.role === 'assistant' && msg.source_pages && msg.source_pages.length > 0 && (
                    <div className="flex flex-wrap gap-1.5 mt-1">
                      <span className="text-xs text-text-muted">Sources:</span>
                      {msg.source_pages.map(page => (
                        <button
                          key={page}
                          onClick={() => jumpToPage(page)}
                          className="text-xs bg-primary/10 text-primary hover:bg-primary/20 px-1.5 py-0.5 rounded transition-colors"
                        >
                          Page {page}
                        </button>
                      ))}
                    </div>
                  )}

                  {msg.is_complete === false && (
                    <div className="flex items-center gap-2 mt-1">
                      <div className="flex items-center gap-1 text-xs text-warning">
                        <AlertCircle className="w-3 h-3" /> Stream interrupted
                      </div>
                      <button
                        onClick={() => handleRetry(idx)}
                        className="flex items-center gap-1 text-xs text-primary hover:underline font-medium cursor-pointer"
                        disabled={isStreaming}
                      >
                        <RefreshCw className={`w-3 h-3 ${isStreaming ? 'animate-spin' : ''}`} /> Retry
                      </button>
                    </div>
                  )}
                </div>
              </motion.div>
            ))
          )}
          <div ref={messagesEndRef} />
        </div>

        {/* Input Area */}
        <div className="absolute bottom-0 left-0 right-0 p-4 bg-gradient-to-t from-background via-background to-transparent">
          {error && (
            <div className="mb-3 px-4 py-2 bg-error/10 border border-error/20 text-error text-xs rounded-lg flex items-center gap-2">
              <AlertCircle className="w-4 h-4 flex-shrink-0" />
              <span className="truncate">{error}</span>
            </div>
          )}
          
          <form onSubmit={handleSend} className="relative max-w-4xl mx-auto flex items-end gap-2">
            <div className="relative flex-1 flex items-end bg-surface border border-border rounded-xl focus-within:border-primary focus-within:ring-1 focus-within:ring-primary/50 transition-all shadow-lg">
              <textarea
                value={input}
                onChange={(e) => setInput(e.target.value)}
                onKeyDown={(e) => {
                  if (e.key === 'Enter' && !e.shiftKey) {
                    e.preventDefault();
                    handleSend(e as any);
                  }
                }}
                placeholder={document?.status === 'PROCESSING' ? "Document is processing..." : "Ask a question... or use 🎤 voice"}
                className="w-full bg-transparent border-none px-4 py-3.5 text-sm text-white focus:outline-none resize-none max-h-32 min-h-[52px]"
                rows={1}
                disabled={isStreaming || document?.status !== 'READY'}
              />
              <div className="mb-1.5 mr-2">
                <VoiceInput onTranscript={(text) => setInput(prev => prev ? prev + " " + text : text)} disabled={isStreaming || document?.status !== 'READY'} />
              </div>
            </div>
            <button
              type="submit"
              disabled={!input.trim() || isStreaming || document?.status !== 'READY'}
              className="w-12 h-[52px] bg-primary hover:bg-primary-hover disabled:opacity-50 disabled:hover:bg-primary text-white rounded-xl flex items-center justify-center transition-colors flex-shrink-0 shadow-lg"
            >
              {isStreaming ? <Loader2 className="w-5 h-5 animate-spin" /> : <Send className="w-5 h-5" />}
            </button>
          </form>
          <div className="text-center mt-2">
            <p className="text-[10px] text-text-muted">AI can make mistakes. Always check the cited source pages.</p>
          </div>
        </div>
      </div>
    </div>
  );
}
