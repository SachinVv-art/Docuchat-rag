"use client";

import { useEffect, useState, useCallback, Suspense } from "react";
import { useRouter, useSearchParams } from "next/navigation";
import { motion, AnimatePresence } from "framer-motion";
import { useDropzone } from "react-dropzone";
import { FileText, Upload, Trash2, MessageSquare, Loader2, RefreshCw, AlertCircle, CheckSquare, Square, X } from "lucide-react";
import { documentsAPI, chatAPI } from "@/lib/api";

interface Document {
  id: string;
  title: string;
  original_filename: string;
  status: 'UPLOADED' | 'PROCESSING' | 'READY' | 'ERROR';
  processing_progress: number;
  file_size_bytes: number;
  created_at: string;
  error_message: string;
  is_ready: boolean;
  language?: string;
}

export default function DocumentsPage() {
  return (
    <Suspense fallback={<div className="flex items-center justify-center h-screen"><Loader2 className="w-8 h-8 animate-spin text-primary" /></div>}>
      <DocumentsPageInner />
    </Suspense>
  );
}

function DocumentsPageInner() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const [documents, setDocuments] = useState<Document[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [isUploading, setIsUploading] = useState(false);
  const [uploadError, setUploadError] = useState<string | null>(null);
  const [selectedIds, setSelectedIds] = useState<Set<string>>(new Set());
  const [isCreatingSession, setIsCreatingSession] = useState(false);

  const fetchDocuments = async () => {
    try {
      const res = await documentsAPI.list();
      setDocuments(res.data.results || res.data); // Handle paginated or unpaginated
    } catch (error) {
      console.error("Failed to fetch documents:", error);
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    fetchDocuments();
    // Poll for status updates if any doc is processing
    const interval = setInterval(() => {
      setDocuments(prev => {
        if (prev.some(d => d.status === 'PROCESSING' || d.status === 'UPLOADED')) {
          fetchDocuments();
        }
        return prev;
      });
    }, 5000);
    return () => clearInterval(interval);
  }, []);

  const onDrop = useCallback(async (acceptedFiles: File[]) => {
    // Support batch upload - upload all accepted files
    const validFiles = acceptedFiles.filter(f => f.size <= 50 * 1024 * 1024);
    if (validFiles.length === 0) {
      setUploadError("All files exceed the 50MB limit.");
      return;
    }
    if (validFiles.length < acceptedFiles.length) {
      setUploadError(`${acceptedFiles.length - validFiles.length} file(s) exceeded 50MB and were skipped.`);
    }

    setIsUploading(true);
    setUploadError(null);
    try {
      // Upload all files concurrently
      await Promise.all(validFiles.map(file => documentsAPI.upload(file)));
      fetchDocuments();
    } catch (error: any) {
      setUploadError(error.response?.data?.error || "Upload failed. Please try again.");
    } finally {
      setIsUploading(false);
    }
  }, []);

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    accept: { 'application/pdf': ['.pdf'] },
    maxFiles: 10, // Allow batch upload
  });

  const handleDelete = async (id: string, e: React.MouseEvent) => {
    e.stopPropagation();
    if (!confirm("Are you sure you want to delete this document?")) return;
    try {
      await documentsAPI.delete(id);
      setDocuments(docs => docs.filter(d => d.id !== id));
      setSelectedIds(prev => { const next = new Set(prev); next.delete(id); return next; });
    } catch (error) {
      console.error("Failed to delete document:", error);
    }
  };

  const handleRetry = async (id: string, e: React.MouseEvent) => {
    e.stopPropagation();
    try {
      await documentsAPI.retry(id);
      fetchDocuments();
    } catch (error) {
      console.error("Failed to retry processing:", error);
    }
  };

  const openChat = (id: string) => {
    router.push(`/app/chat?document_id=${id}`);
  };

  const toggleSelect = (id: string, e: React.MouseEvent) => {
    e.stopPropagation();
    setSelectedIds(prev => {
      const next = new Set(prev);
      if (next.has(id)) next.delete(id);
      else next.add(id);
      return next;
    });
  };

  const handleMultiDocChat = async () => {
    if (selectedIds.size === 0) return;
    setIsCreatingSession(true);
    try {
      const ids = Array.from(selectedIds);
      if (ids.length === 1) {
        // Single doc, use normal chat
        openChat(ids[0]);
        return;
      }
      const res = await chatAPI.createMultiDocSession(ids);
      const sessionId = res.data.id;
      const firstDocId = ids[0];
      router.push(`/app/chat?document_id=${firstDocId}&session_id=${sessionId}`);
    } catch (error: any) {
      console.error("Failed to create multi-doc session:", error);
      setUploadError(error.response?.data?.error || "Failed to create chat session.");
    } finally {
      setIsCreatingSession(false);
    }
  };

  const readyDocs = documents.filter(d => d.is_ready);
  const selectedReadyCount = Array.from(selectedIds).filter(id => readyDocs.some(d => d.id === id)).length;

  return (
    <div className="p-6 max-w-6xl mx-auto space-y-8 pb-24">
      <div className="flex flex-col md:flex-row justify-between items-start md:items-center gap-4">
        <div>
          <h1 className="text-3xl font-bold">Your Documents</h1>
          <p className="text-text-muted mt-1">Upload and manage your PDF files. Select multiple to chat across documents.</p>
        </div>
      </div>

      {uploadError && (
        <div className="bg-error/10 border border-error/30 text-error px-4 py-3 rounded-lg flex items-center gap-2">
          <AlertCircle className="w-5 h-5" />
          <span>{uploadError}</span>
        </div>
      )}

      {/* Upload Area */}
      <div
        {...getRootProps()}
        className={`border-2 border-dashed rounded-2xl p-10 text-center cursor-pointer transition-colors ${
          isDragActive ? 'border-primary bg-primary/5' : 'border-border hover:border-primary/50 hover:bg-surface-2/50 bg-surface'
        }`}
      >
        <input {...getInputProps()} />
        <div className="w-16 h-16 bg-surface-2 rounded-full flex items-center justify-center mx-auto mb-4">
          {isUploading ? (
            <Loader2 className="w-8 h-8 text-primary animate-spin" />
          ) : (
            <Upload className="w-8 h-8 text-primary" />
          )}
        </div>
        <h3 className="text-xl font-semibold mb-2">
          {isUploading ? "Uploading..." : isDragActive ? "Drop PDFs here" : "Click or drag PDFs to upload"}
        </h3>
        <p className="text-text-muted text-sm">
          Supports .pdf files up to 50MB — upload multiple at once
        </p>
      </div>

      {/* Document List */}
      <div>
        <h2 className="text-xl font-semibold mb-4">Recent Documents</h2>
        {isLoading ? (
          <div className="flex items-center justify-center py-12 text-text-muted">
            <Loader2 className="w-6 h-6 animate-spin mr-2" /> Loading documents...
          </div>
        ) : documents.length === 0 ? (
          <div className="text-center py-12 bg-surface rounded-2xl border border-border">
            <FileText className="w-12 h-12 text-border mx-auto mb-3" />
            <p className="text-text-muted">No documents uploaded yet.</p>
          </div>
        ) : (
          <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-4">
            {documents.map((doc) => (
              <motion.div
                key={doc.id}
                layout
                initial={{ opacity: 0, scale: 0.95 }}
                animate={{ opacity: 1, scale: 1 }}
                className={`bg-surface border rounded-xl p-5 hover:border-primary/50 transition-all flex flex-col group cursor-pointer relative ${
                  selectedIds.has(doc.id) ? 'border-primary ring-1 ring-primary/30' : 'border-border'
                }`}
                onClick={() => doc.is_ready ? openChat(doc.id) : null}
              >
                {/* Selection Checkbox */}
                {doc.is_ready && (
                  <button
                    onClick={(e) => toggleSelect(doc.id, e)}
                    className={`absolute top-3 right-3 p-0.5 rounded transition-all ${
                      selectedIds.has(doc.id)
                        ? 'text-primary opacity-100'
                        : 'text-text-muted opacity-0 group-hover:opacity-100'
                    }`}
                    title={selectedIds.has(doc.id) ? "Deselect" : "Select for multi-doc chat"}
                  >
                    {selectedIds.has(doc.id) ? (
                      <CheckSquare className="w-5 h-5" />
                    ) : (
                      <Square className="w-5 h-5" />
                    )}
                  </button>
                )}

                <div className="flex items-start justify-between mb-4 pr-6">
                  <div className="w-10 h-10 bg-primary/15 rounded-lg flex items-center justify-center flex-shrink-0">
                    <FileText className="w-5 h-5 text-primary" />
                  </div>
                  <div className="flex gap-2 opacity-0 group-hover:opacity-100 transition-opacity">
                    <button
                      onClick={(e) => handleDelete(doc.id, e)}
                      className="p-1.5 text-text-muted hover:text-error hover:bg-error/10 rounded-md transition-colors"
                      title="Delete"
                    >
                      <Trash2 className="w-4 h-4" />
                    </button>
                  </div>
                </div>
                
                <h3 className="font-semibold text-white truncate mb-1" title={doc.title}>{doc.title}</h3>
                <p className="text-xs text-text-muted mb-4">
                  {(doc.file_size_bytes / (1024 * 1024)).toFixed(2)} MB • {new Date(doc.created_at).toLocaleDateString()}
                  {doc.language && doc.language !== 'English' && (
                    <span className="ml-1.5 px-1.5 py-0.5 bg-primary/10 text-primary rounded text-[10px] font-medium">{doc.language}</span>
                  )}
                </p>

                <div className="mt-auto pt-4 border-t border-border flex items-center justify-between">
                  {doc.status === 'READY' && (
                    <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-md text-xs font-medium bg-success/15 text-success">
                      <span className="w-1.5 h-1.5 rounded-full bg-success"></span> Ready
                    </span>
                  )}
                  {(doc.status === 'PROCESSING' || doc.status === 'UPLOADED') && (
                    <div className="flex-1 mr-4">
                      <div className="flex justify-between text-xs mb-1">
                        <span className="text-text-muted">Processing...</span>
                        <span className="text-primary">{doc.processing_progress}%</span>
                      </div>
                      <div className="w-full bg-surface-2 rounded-full h-1.5">
                        <div className="bg-primary h-1.5 rounded-full transition-all duration-500" style={{ width: `${doc.processing_progress}%` }}></div>
                      </div>
                    </div>
                  )}
                  {doc.status === 'ERROR' && (
                    <div className="flex items-center justify-between w-full">
                      <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-md text-xs font-medium bg-error/15 text-error truncate" title={doc.error_message}>
                        <AlertCircle className="w-3.5 h-3.5" /> Failed
                      </span>
                      <button onClick={(e) => handleRetry(doc.id, e)} className="text-primary hover:text-primary-hover text-xs font-medium flex items-center gap-1">
                        <RefreshCw className="w-3 h-3" /> Retry
                      </button>
                    </div>
                  )}
                  
                  {doc.status === 'READY' && (
                    <button
                      className="text-primary hover:text-primary-hover text-sm font-medium flex items-center gap-1.5"
                    >
                      <MessageSquare className="w-4 h-4" /> Chat
                    </button>
                  )}
                </div>
              </motion.div>
            ))}
          </div>
        )}
      </div>

      {/* Floating Selection Action Bar */}
      <AnimatePresence>
        {selectedIds.size > 0 && (
          <motion.div
            initial={{ y: 100, opacity: 0 }}
            animate={{ y: 0, opacity: 1 }}
            exit={{ y: 100, opacity: 0 }}
            transition={{ type: 'spring', damping: 20, stiffness: 300 }}
            className="fixed bottom-6 left-1/2 -translate-x-1/2 z-50"
          >
            <div className="bg-surface border border-primary/30 rounded-2xl px-6 py-3 flex items-center gap-4 shadow-2xl shadow-primary/10 backdrop-blur-xl">
              <span className="text-sm font-medium text-text">
                {selectedIds.size} document{selectedIds.size > 1 ? 's' : ''} selected
              </span>
              <button
                onClick={handleMultiDocChat}
                disabled={isCreatingSession || selectedReadyCount === 0}
                className="bg-primary hover:bg-primary-hover text-white px-5 py-2 rounded-xl text-sm font-semibold transition-colors flex items-center gap-2 disabled:opacity-50"
              >
                {isCreatingSession ? (
                  <Loader2 className="w-4 h-4 animate-spin" />
                ) : (
                  <MessageSquare className="w-4 h-4" />
                )}
                Chat with Selected
              </button>
              <button
                onClick={() => setSelectedIds(new Set())}
                className="p-2 text-text-muted hover:text-error hover:bg-error/10 rounded-lg transition-colors"
                title="Clear selection"
              >
                <X className="w-4 h-4" />
              </button>
            </div>
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  );
}
