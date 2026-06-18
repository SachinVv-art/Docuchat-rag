"use client";
import { useState, useEffect } from "react";
import { documentsAPI } from "@/lib/api";
import {
  Merge, Scissors, Archive, RotateCw,
  Droplets, Lock, Unlock, EyeOff, Type,
  FileText, Image, ScanText, FileType,
  Table, Presentation, ImageIcon, Code,
  FileInput, Images
} from "lucide-react";

const API = process.env.NEXT_PUBLIC_API_URL;

function getToken() {
  return localStorage.getItem("access_token");
}

async function downloadFile(
  url: string,
  method: string = 'POST',
  body: any = null,
  filename: string = 'download'
) {
  const response = await fetch(url, {
    method,
    headers: {
      'Content-Type': 'application/json',
      'Authorization': `Bearer ${getToken()}`,
    },
    body: body ? JSON.stringify(body) : null,
  });

  if (!response.ok) {
    // Safely parse error — backend may return HTML (404/500) instead of JSON
    const contentType = response.headers.get('content-type') || '';
    if (contentType.includes('application/json')) {
      const err = await response.json();
      throw new Error(err.error || err.detail || `Request failed (${response.status})`);
    } else {
      const text = await response.text();
      // Extract meaningful message from HTML if possible
      const match = text.match(/<title>(.*?)<\/title>/i);
      throw new Error(match ? match[1] : `Request failed (${response.status})`);
    }
  }

  const blob = await response.blob();
  const link = document.createElement('a');
  link.href = window.URL.createObjectURL(blob);
  link.download = filename;
  link.click();
}

// ─────────────────────────────────────────
// TOOL COMPONENTS
// ─────────────────────────────────────────

function ToolCard({ icon: Icon, title, description, children }: any) {
  return (
    <div className="bg-[#111827] border border-gray-800
                    rounded-xl p-6 flex flex-col gap-4">
      <div className="flex items-center gap-3">
        <div className="bg-[#E5533C]/10 p-2 rounded-lg">
          <Icon className="w-6 h-6 text-[#E5533C]" />
        </div>
        <div>
          <h3 className="text-white font-semibold">{title}</h3>
          <p className="text-gray-400 text-sm">{description}</p>
        </div>
      </div>
      {children}
    </div>
  );
}

function DocSelect({ value, onChange, documents, multiple = false }: any) {
  return (
    <select
      multiple={multiple}
      value={value}
      onChange={onChange}
      className="w-full bg-gray-800 border border-gray-700 rounded-lg px-3 py-2 text-white text-sm h-auto"
    >
      {!multiple && <option value="">Select Document</option>}
      {documents.map((doc: any) => (
        <option key={doc.id} value={doc.id}>{doc.title}</option>
      ))}
    </select>
  );
}

function ActionButton({ onClick, loading, label = "Download" }: any) {
  return (
    <button
      onClick={onClick}
      disabled={loading}
      className="w-full bg-[#E5533C] hover:bg-[#CC3D28]
                 disabled:opacity-50 text-white py-2 rounded-lg
                 font-semibold transition-colors text-sm"
    >
      {loading ? "Processing..." : `⬇ ${label}`}
    </button>
  );
}

// ─────────────────────────────────────────
// MAIN PAGE
// ─────────────────────────────────────────

export default function ToolsPage() {
  const [loading, setLoading] = useState<any>({});
  const [error, setError] = useState<any>({});
  const [documents, setDocuments] = useState<any[]>([]);

  useEffect(() => {
    documentsAPI.list().then(res => {
      setDocuments(res.data.results || res.data);
    }).catch(err => console.error("Failed to fetch documents", err));
  }, []);

  const setLoad = (key: string, val: boolean) =>
    setLoading((prev: any) => ({ ...prev, [key]: val }));
  const setErr = (key: string, val: string) =>
    setError((prev: any) => ({ ...prev, [key]: val }));

  const run = async (key: string, fn: any) => {
    setLoad(key, true);
    setErr(key, '');
    try {
      await fn();
    } catch (e: any) {
      setErr(key, e.message);
    } finally {
      setLoad(key, false);
    }
  };

  // State for each tool
  const [mergeIds, setMergeIds] = useState<string[]>([]);
  const [splitId, setSplitId] = useState("");
  const [compressId, setCompressId] = useState("");
  const [compressLevel, setCompressLevel] = useState("medium");
  const [rotateId, setRotateId] = useState("");
  const [rotateDeg, setRotateDeg] = useState("90");
  const [watermarkId, setWatermarkId] = useState("");
  const [watermarkText, setWatermarkText] = useState("CONFIDENTIAL");
  const [encryptId, setEncryptId] = useState("");
  const [encryptPass, setEncryptPass] = useState("");
  const [decryptId, setDecryptId] = useState("");
  const [decryptPass, setDecryptPass] = useState("");
  const [redactId, setRedactId] = useState("");
  const [redactTerms, setRedactTerms] = useState("");
  const [addTextId, setAddTextId] = useState("");
  const [addText, setAddText] = useState("");
  const [extractTextId, setExtractTextId] = useState("");
  const [extractImgId, setExtractImgId] = useState("");
  const [ocrId, setOcrId] = useState("");
  const [convertId, setConvertId] = useState("");
  const [convertFmt, setConvertFmt] = useState("word");

  return (
    <main className="min-h-screen bg-[#0A0E1A] text-white p-8 overflow-y-auto">

      {/* Header */}
      <div className="mb-8">
        <h1 className="text-4xl font-bold">
          PDF <span className="text-[#E5533C]">Tools</span>
        </h1>
        <p className="text-gray-400 mt-2">
          20+ PDF operations — all free, all instant
        </p>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2
                      lg:grid-cols-3 gap-6 pb-24">

        {/* 1. MERGE */}
        <ToolCard
          icon={Merge}
          title="Merge PDFs"
          description="Combine multiple PDFs into one"
        >
          <DocSelect 
            multiple={true}
            value={mergeIds}
            onChange={(e: any) => setMergeIds(Array.from(e.target.selectedOptions, (option: any) => option.value))}
            documents={documents}
          />
          {error['merge'] && (
            <p className="text-red-400 text-xs">{error['merge']}</p>
          )}
          <ActionButton
            loading={loading['merge']}
            onClick={() => {
              if (mergeIds.length < 2) {
                setErr('merge', 'Please select at least 2 documents to merge.');
                return;
              }
              run('merge', () =>
                downloadFile(
                  `${API}/api/tools/merge/`,
                  'POST',
                  { document_ids: mergeIds },
                  'merged.pdf'
                )
              );
            }}
          />
        </ToolCard>

        {/* 2. SPLIT */}
        <ToolCard
          icon={Scissors}
          title="Split PDF"
          description="Split PDF into separate pages"
        >
          <DocSelect value={splitId} onChange={(e: any) => setSplitId(e.target.value)} documents={documents} />
          {error['split'] && (
            <p className="text-red-400 text-xs">{error['split']}</p>
          )}
          <ActionButton
            loading={loading['split']}
            onClick={() => {
              if (!splitId) { setErr('split', 'Please select a document.'); return; }
              run('split', () =>
                downloadFile(
                  `${API}/api/tools/${splitId}/split/`,
                  'POST',
                  {},
                  'split_pages.zip'
                )
              );
            }}
          />
        </ToolCard>

        {/* 3. COMPRESS */}
        <ToolCard
          icon={Archive}
          title="Compress PDF"
          description="Reduce file size"
        >
          <DocSelect value={compressId} onChange={(e: any) => setCompressId(e.target.value)} documents={documents} />
          <select
            value={compressLevel}
            onChange={e => setCompressLevel(e.target.value)}
            className="w-full bg-gray-800 border border-gray-700
                       rounded-lg px-3 py-2 text-white text-sm"
          >
            <option value="low">Low (Best Quality)</option>
            <option value="medium">Medium (Balanced)</option>
            <option value="high">High (Smallest Size)</option>
          </select>
          {error['compress'] && (
            <p className="text-red-400 text-xs">{error['compress']}</p>
          )}
          <ActionButton
            loading={loading['compress']}
            onClick={() => {
              if (!compressId) { setErr('compress', 'Please select a document.'); return; }
              run('compress', () =>
                downloadFile(
                  `${API}/api/tools/${compressId}/compress/`,
                  'POST',
                  { level: compressLevel },
                  'compressed.pdf'
                )
              );
            }}
          />
        </ToolCard>

        {/* 4. ROTATE */}
        <ToolCard
          icon={RotateCw}
          title="Rotate Pages"
          description="Rotate PDF pages"
        >
          <DocSelect value={rotateId} onChange={(e: any) => setRotateId(e.target.value)} documents={documents} />
          <select
            value={rotateDeg}
            onChange={e => setRotateDeg(e.target.value)}
            className="w-full bg-gray-800 border border-gray-700
                       rounded-lg px-3 py-2 text-white text-sm"
          >
            <option value="90">90° Clockwise</option>
            <option value="180">180° Flip</option>
            <option value="270">270° Counter-clockwise</option>
          </select>
          {error['rotate'] && (
            <p className="text-red-400 text-xs">{error['rotate']}</p>
          )}
          <ActionButton
            loading={loading['rotate']}
            onClick={() => {
              if (!rotateId) { setErr('rotate', 'Please select a document.'); return; }
              run('rotate', () =>
                downloadFile(
                  `${API}/api/tools/${rotateId}/rotate/`,
                  'POST',
                  { degrees: parseInt(rotateDeg) },
                  'rotated.pdf'
                )
              );
            }}
          />
        </ToolCard>

        {/* 5. WATERMARK */}
        <ToolCard
          icon={Droplets}
          title="Add Watermark"
          description="Add text watermark to all pages"
        >
          <DocSelect value={watermarkId} onChange={(e: any) => setWatermarkId(e.target.value)} documents={documents} />
          <input
            placeholder="Watermark text"
            value={watermarkText}
            onChange={e => setWatermarkText(e.target.value)}
            className="w-full bg-gray-800 border border-gray-700
                       rounded-lg px-3 py-2 text-white text-sm"
          />
          {error['watermark'] && (
            <p className="text-red-400 text-xs">{error['watermark']}</p>
          )}
          <ActionButton
            loading={loading['watermark']}
            onClick={() => {
              if (!watermarkId) { setErr('watermark', 'Please select a document.'); return; }
              run('watermark', () =>
                downloadFile(
                  `${API}/api/tools/${watermarkId}/watermark/`,
                  'POST',
                  { text: watermarkText },
                  'watermarked.pdf'
                )
              );
            }}
          />
        </ToolCard>

        {/* 6. ENCRYPT */}
        <ToolCard
          icon={Lock}
          title="Encrypt PDF"
          description="Password protect your PDF"
        >
          <DocSelect value={encryptId} onChange={(e: any) => setEncryptId(e.target.value)} documents={documents} />
          <input
            type="password"
            placeholder="Set password"
            value={encryptPass}
            onChange={e => setEncryptPass(e.target.value)}
            className="w-full bg-gray-800 border border-gray-700
                       rounded-lg px-3 py-2 text-white text-sm"
          />
          {error['encrypt'] && (
            <p className="text-red-400 text-xs">{error['encrypt']}</p>
          )}
          <ActionButton
            loading={loading['encrypt']}
            onClick={() => {
              if (!encryptId) { setErr('encrypt', 'Please select a document.'); return; }
              if (!encryptPass) { setErr('encrypt', 'Please enter a password.'); return; }
              run('encrypt', () =>
                downloadFile(
                  `${API}/api/tools/${encryptId}/encrypt/`,
                  'POST',
                  { password: encryptPass },
                  'encrypted.pdf'
                )
              );
            }}
          />
        </ToolCard>

        {/* 7. DECRYPT */}
        <ToolCard
          icon={Unlock}
          title="Decrypt PDF"
          description="Remove PDF password"
        >
          <DocSelect value={decryptId} onChange={(e: any) => setDecryptId(e.target.value)} documents={documents} />
          <input
            type="password"
            placeholder="Enter password"
            value={decryptPass}
            onChange={e => setDecryptPass(e.target.value)}
            className="w-full bg-gray-800 border border-gray-700
                       rounded-lg px-3 py-2 text-white text-sm"
          />
          {error['decrypt'] && (
            <p className="text-red-400 text-xs">{error['decrypt']}</p>
          )}
          <ActionButton
            loading={loading['decrypt']}
            onClick={() => {
              if (!decryptId) { setErr('decrypt', 'Please select a document.'); return; }
              if (!decryptPass) { setErr('decrypt', 'Please enter the password.'); return; }
              run('decrypt', () =>
                downloadFile(
                  `${API}/api/tools/${decryptId}/decrypt/`,
                  'POST',
                  { password: decryptPass },
                  'decrypted.pdf'
                )
              );
            }}
          />
        </ToolCard>

        {/* 8. REDACT */}
        <ToolCard
          icon={EyeOff}
          title="Redact PDF"
          description="Black out sensitive text"
        >
          <DocSelect value={redactId} onChange={(e: any) => setRedactId(e.target.value)} documents={documents} />
          <input
            placeholder="Terms to redact (comma separated)"
            value={redactTerms}
            onChange={e => setRedactTerms(e.target.value)}
            className="w-full bg-gray-800 border border-gray-700
                       rounded-lg px-3 py-2 text-white text-sm"
          />
          {error['redact'] && (
            <p className="text-red-400 text-xs">{error['redact']}</p>
          )}
          <ActionButton
            loading={loading['redact']}
            onClick={() => {
              if (!redactId) { setErr('redact', 'Please select a document.'); return; }
              if (!redactTerms.trim()) { setErr('redact', 'Please enter terms to redact.'); return; }
              run('redact', () =>
                downloadFile(
                  `${API}/api/tools/${redactId}/redact/`,
                  'POST',
                  { terms: redactTerms.split(',').map(t => t.trim()) },
                  'redacted.pdf'
                )
              );
            }}
          />
        </ToolCard>

        {/* 9. ADD TEXT */}
        <ToolCard
          icon={Type}
          title="Add Text"
          description="Insert text into PDF"
        >
          <DocSelect value={addTextId} onChange={(e: any) => setAddTextId(e.target.value)} documents={documents} />
          <input
            placeholder="Text to add"
            value={addText}
            onChange={e => setAddText(e.target.value)}
            className="w-full bg-gray-800 border border-gray-700
                       rounded-lg px-3 py-2 text-white text-sm"
          />
          {error['addtext'] && (
            <p className="text-red-400 text-xs">{error['addtext']}</p>
          )}
          <ActionButton
            loading={loading['addtext']}
            onClick={() => {
              if (!addTextId) { setErr('addtext', 'Please select a document.'); return; }
              if (!addText.trim()) { setErr('addtext', 'Please enter text to add.'); return; }
              run('addtext', () =>
                downloadFile(
                  `${API}/api/tools/${addTextId}/add-text/`,
                  'POST',
                  { text: addText, page: 1, x: 100, y: 100 },
                  'edited.pdf'
                )
              );
            }}
          />
        </ToolCard>

        {/* 10. EXTRACT TEXT */}
        <ToolCard
          icon={FileText}
          title="Extract Text"
          description="Extract all text from PDF"
        >
          <DocSelect value={extractTextId} onChange={(e: any) => setExtractTextId(e.target.value)} documents={documents} />
          {error['extracttext'] && (
            <p className="text-red-400 text-xs">
              {error['extracttext']}
            </p>
          )}
          <ActionButton
            loading={loading['extracttext']}
            label="Extract & Download"
            onClick={() => {
              if (!extractTextId) { setErr('extracttext', 'Please select a document.'); return; }
              run('extracttext', () =>
                downloadFile(
                  `${API}/api/tools/${extractTextId}/extract-text/`,
                  'POST',
                  { download: true },
                  'extracted_text.txt'
                )
              );
            }}
          />
        </ToolCard>

        {/* 11. EXTRACT IMAGES */}
        <ToolCard
          icon={ImageIcon}
          title="Extract Images"
          description="Pull all images from PDF"
        >
          <DocSelect value={extractImgId} onChange={(e: any) => setExtractImgId(e.target.value)} documents={documents} />
          {error['extractimg'] && (
            <p className="text-red-400 text-xs">
              {error['extractimg']}
            </p>
          )}
          <ActionButton
            loading={loading['extractimg']}
            label="Extract & Download"
            onClick={() => {
              if (!extractImgId) { setErr('extractimg', 'Please select a document.'); return; }
              run('extractimg', () =>
                downloadFile(
                  `${API}/api/tools/${extractImgId}/extract-images/`,
                  'POST',
                  {},
                  'images.zip'
                )
              );
            }}
          />
        </ToolCard>

        {/* 12. OCR */}
        <ToolCard
          icon={ScanText}
          title="OCR PDF"
          description="Make scanned PDF searchable"
        >
          <DocSelect value={ocrId} onChange={(e: any) => setOcrId(e.target.value)} documents={documents} />
          {error['ocr'] && (
            <p className="text-red-400 text-xs">{error['ocr']}</p>
          )}
          <ActionButton
            loading={loading['ocr']}
            label="Run OCR & Download"
            onClick={() => {
              if (!ocrId) { setErr('ocr', 'Please select a document.'); return; }
              run('ocr', () =>
                downloadFile(
                  `${API}/api/tools/${ocrId}/ocr/`,
                  'POST',
                  { language: 'eng' },
                  'ocr_document.pdf'
                )
              );
            }}
          />
        </ToolCard>

        {/* 13-17. CONVERT FROM PDF */}
        <ToolCard
          icon={FileType}
          title="Convert PDF"
          description="PDF to Word, Excel, PPT, Images, Markdown"
        >
          <DocSelect value={convertId} onChange={(e: any) => setConvertId(e.target.value)} documents={documents} />
          <select
            value={convertFmt}
            onChange={e => setConvertFmt(e.target.value)}
            className="w-full bg-gray-800 border border-gray-700
                       rounded-lg px-3 py-2 text-white text-sm"
          >
            <option value="word">PDF → Word (.docx)</option>
            <option value="excel">PDF → Excel (.xlsx)</option>
            <option value="ppt">PDF → PowerPoint (.pptx)</option>
            <option value="images">PDF → Images (.zip)</option>
            <option value="markdown">PDF → Markdown (.md)</option>
            <option value="text">PDF → Text (.txt)</option>
          </select>
          {error['convert'] && (
            <p className="text-red-400 text-xs">{error['convert']}</p>
          )}
          <ActionButton
            loading={loading['convert']}
            label="Convert & Download"
            onClick={() => {
              if (!convertId) { setErr('convert', 'Please select a document first.'); return; }
              run('convert', () =>
                downloadFile(
                  `${API}/api/tools/${convertId}/convert/`,
                  'POST',
                  { format: convertFmt },
                  `converted.${
                    convertFmt === 'word' ? 'docx' :
                    convertFmt === 'excel' ? 'xlsx' :
                    convertFmt === 'ppt' ? 'pptx' :
                    convertFmt === 'images' ? 'zip' :
                    convertFmt === 'markdown' ? 'md' : 'txt'
                  }`
                )
              );
            }}
          />
        </ToolCard>

        {/* 18. WORD TO PDF */}
        <ToolCard
          icon={FileInput}
          title="Word to PDF"
          description="Convert .docx file to PDF"
        >
          <input
            type="file"
            accept=".docx"
            onChange={async (e) => {
              const file = e.target.files?.[0];
              if (!file) return;

              setLoad('word2pdf', true);
              setErr('word2pdf', '');

              const formData = new FormData();
              formData.append('file', file);

              try {
                const res = await fetch(
                  `${API}/api/tools/word-to-pdf/`,
                  {
                    method: 'POST',
                    headers: {
                      'Authorization': `Bearer ${getToken()}`,
                    },
                    body: formData,
                  }
                );

                if (!res.ok) {
                  const contentType = res.headers.get('content-type') || '';
                  if (contentType.includes('application/json')) {
                    const err = await res.json();
                    throw new Error(err.error || err.detail || 'Conversion failed');
                  } else {
                    const text = await res.text();
                    const match = text.match(/<title>(.*?)<\/title>/i);
                    throw new Error(match ? match[1] : `Conversion failed (${res.status})`);
                  }
                }

                const blob = await res.blob();
                const link = document.createElement('a');
                link.href = URL.createObjectURL(blob);
                link.download = 'converted.pdf';
                link.click();
              } catch (err: any) {
                setErr('word2pdf', err.message);
              } finally {
                setLoad('word2pdf', false);
              }
            }}
            className="w-full bg-gray-800 border border-gray-700
                       rounded-lg px-3 py-2 text-white text-sm
                       file:mr-4 file:py-1 file:px-3
                       file:rounded file:border-0
                       file:bg-[#E5533C] file:text-white
                       file:text-sm file:cursor-pointer"
          />
          {loading['word2pdf'] && (
            <p className="text-yellow-400 text-xs">Converting...</p>
          )}
          {error['word2pdf'] && (
            <p className="text-red-400 text-xs">{error['word2pdf']}</p>
          )}
        </ToolCard>

        {/* 19. IMAGES TO PDF */}
        <ToolCard
          icon={Images}
          title="Images to PDF"
          description="Combine images into one PDF"
        >
          <input
            type="file"
            accept="image/*"
            multiple
            onChange={async (e) => {
              const files = Array.from(e.target.files || []);
              if (!files.length) return;

              setLoad('img2pdf', true);
              setErr('img2pdf', '');

              const formData = new FormData();
              files.forEach(file => {
                formData.append('images', file);
              });

              try {
                const res = await fetch(
                  `${API}/api/tools/images-to-pdf/`,
                  {
                    method: 'POST',
                    headers: {
                      'Authorization': `Bearer ${getToken()}`,
                    },
                    body: formData,
                  }
                );

                if (!res.ok) {
                  const contentType = res.headers.get('content-type') || '';
                  if (contentType.includes('application/json')) {
                    const err = await res.json();
                    throw new Error(err.error || err.detail || 'Conversion failed');
                  } else {
                    const text = await res.text();
                    const match = text.match(/<title>(.*?)<\/title>/i);
                    throw new Error(match ? match[1] : `Conversion failed (${res.status})`);
                  }
                }

                const blob = await res.blob();
                const link = document.createElement('a');
                link.href = URL.createObjectURL(blob);
                link.download = 'images.pdf';
                link.click();
              } catch (err: any) {
                setErr('img2pdf', err.message);
              } finally {
                setLoad('img2pdf', false);
              }
            }}
            className="w-full bg-gray-800 border border-gray-700
                       rounded-lg px-3 py-2 text-white text-sm
                       file:mr-4 file:py-1 file:px-3
                       file:rounded file:border-0
                       file:bg-[#E5533C] file:text-white
                       file:text-sm file:cursor-pointer"
          />
          {loading['img2pdf'] && (
            <p className="text-yellow-400 text-xs">
              Converting {loading['img2pdf']} images...
            </p>
          )}
          {error['img2pdf'] && (
            <p className="text-red-400 text-xs">{error['img2pdf']}</p>
          )}
        </ToolCard>

      </div>
    </main>
  );
}
