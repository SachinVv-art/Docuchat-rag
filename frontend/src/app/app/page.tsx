"use client";

import { useEffect, useState, useCallback, Suspense } from "react";
import { useRouter, useSearchParams } from "next/navigation";
import { motion } from "framer-motion";
import { useDropzone } from "react-dropzone";
import { FileText, Upload, Trash2, MessageSquare, Loader2, RefreshCw, AlertCircle } from "lucide-react";
import { documentsAPI } from "@/lib/api";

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
    const file = acceptedFiles[0];
    if (!file) return;

    if (file.size > 50 * 1024 * 1024) {
      setUploadError("File size exceeds the 50MB limit.");
      return;
    }

    setIsUploading(true);
    setUploadError(null);
    try {
      await documentsAPI.upload(file);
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
    maxFiles: 1,
  });

  const handleDelete = async (id: string, e: React.MouseEvent) => {
    e.stopPropagation();
    if (!confirm("Are you sure you want to delete this document?")) return;
    try {
      await documentsAPI.delete(id);
      setDocuments(docs => docs.filter(d => d.id !== id));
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

  return (
    <div className="p-6 max-w-6xl mx-auto space-y-8">
      <div className="flex flex-col md:flex-row justify-between items-start md:items-center gap-4">
        <div>
          <h1 className="text-3xl font-bold">Your Documents</h1>
          <p className="text-text-muted mt-1">Upload and manage your PDF files.</p>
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
          {isUploading ? "Uploading..." : isDragActive ? "Drop PDF here" : "Click or drag PDF to upload"}
        </h3>
        <p className="text-text-muted text-sm">
          Supports .pdf files up to 50MB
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
                className="bg-surface border border-border rounded-xl p-5 hover:border-primary/50 transition-colors flex flex-col group cursor-pointer"
                onClick={() => doc.is_ready ? openChat(doc.id) : null}
              >
                <div className="flex items-start justify-between mb-4">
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
    </div>
  );
}
