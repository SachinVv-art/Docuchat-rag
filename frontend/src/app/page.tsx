"use client";

import { motion } from "framer-motion";
import Link from "next/link";
import {
  MessageSquare, FileText, Merge, Scissors, Minimize2,
  ScanLine, Upload, Zap, Shield, Clock, ChevronRight,
  Star, ArrowRight, Check, Menu, X
} from "lucide-react";
import { useState } from "react";

const fadeInUp = {
  hidden: { opacity: 0, y: 30 },
  visible: { opacity: 1, y: 0 },
};

const stagger = {
  visible: { transition: { staggerChildren: 0.1 } },
};

// ─── Navbar ───
function Navbar() {
  const [mobileOpen, setMobileOpen] = useState(false);
  return (
    <nav className="fixed top-0 w-full z-50 glass">
      <div className="max-w-7xl mx-auto px-6 py-4 flex items-center justify-between">
        <Link href="/" className="flex items-center gap-2">
          <div className="w-9 h-9 bg-primary rounded-lg flex items-center justify-center">
            <FileText className="w-5 h-5 text-white" />
          </div>
          <span className="text-xl font-bold text-white">DocuChat<span className="text-primary">.AI</span></span>
        </Link>
        <div className="hidden md:flex items-center gap-8">
          <a href="#features" className="text-text-muted hover:text-white transition-colors text-sm">Features</a>
          <a href="#how-it-works" className="text-text-muted hover:text-white transition-colors text-sm">How It Works</a>
          <a href="#tools" className="text-text-muted hover:text-white transition-colors text-sm">PDF Tools</a>
          <a href="#pricing" className="text-text-muted hover:text-white transition-colors text-sm">Pricing</a>
        </div>
        <div className="hidden md:flex items-center gap-4">
          <Link href="/login" className="text-text-muted hover:text-white transition-colors text-sm font-medium">Log In</Link>
          <Link href="/register" className="bg-primary hover:bg-primary-hover text-white px-5 py-2.5 rounded-lg text-sm font-semibold transition-all hover:shadow-lg hover:shadow-primary/25">
            Try Free
          </Link>
        </div>
        <button className="md:hidden text-white" onClick={() => setMobileOpen(!mobileOpen)}>
          {mobileOpen ? <X className="w-6 h-6" /> : <Menu className="w-6 h-6" />}
        </button>
      </div>
      {mobileOpen && (
        <div className="md:hidden glass border-t border-border px-6 py-4 flex flex-col gap-4">
          <a href="#features" className="text-text-muted hover:text-white text-sm">Features</a>
          <a href="#how-it-works" className="text-text-muted hover:text-white text-sm">How It Works</a>
          <a href="#tools" className="text-text-muted hover:text-white text-sm">PDF Tools</a>
          <a href="#pricing" className="text-text-muted hover:text-white text-sm">Pricing</a>
          <Link href="/login" className="text-text-muted hover:text-white text-sm">Log In</Link>
          <Link href="/register" className="bg-primary text-white px-5 py-2.5 rounded-lg text-sm font-semibold text-center">Try Free</Link>
        </div>
      )}
    </nav>
  );
}

// ─── Hero ───
function Hero() {
  return (
    <section className="relative min-h-screen flex items-center justify-center pt-20 overflow-hidden">
      <div className="absolute inset-0 bg-grid opacity-20" />
      <div className="absolute top-1/4 left-1/4 w-96 h-96 bg-primary/10 rounded-full blur-[128px]" />
      <div className="absolute bottom-1/4 right-1/4 w-64 h-64 bg-blue-500/10 rounded-full blur-[96px]" />
      <motion.div
        className="relative z-10 max-w-5xl mx-auto px-6 text-center"
        initial="hidden" animate="visible" variants={stagger}
      >
        <motion.div variants={fadeInUp} className="inline-flex items-center gap-2 px-4 py-2 rounded-full glass mb-8">
          <Zap className="w-4 h-4 text-primary" />
          <span className="text-sm text-text-muted">Powered by AI — 100% Free</span>
        </motion.div>
        <motion.h1 variants={fadeInUp} className="text-5xl md:text-7xl font-extrabold leading-tight mb-6">
          Chat with Your<br />
          <span className="text-gradient">PDF Documents</span>
        </motion.h1>
        <motion.p variants={fadeInUp} className="text-lg md:text-xl text-text-muted max-w-2xl mx-auto mb-10">
          Upload any PDF and get instant, AI-powered answers with page citations.
          Merge, split, compress, and OCR your documents — all in one place.
        </motion.p>
        <motion.div variants={fadeInUp} className="flex flex-col sm:flex-row gap-4 justify-center">
          <Link
            href="/register"
            className="group bg-primary hover:bg-primary-hover text-white px-8 py-4 rounded-xl text-lg font-semibold transition-all hover:shadow-xl hover:shadow-primary/30 flex items-center justify-center gap-2 animate-pulse-glow"
          >
            Start Chatting Free <ArrowRight className="w-5 h-5 group-hover:translate-x-1 transition-transform" />
          </Link>
          <a
            href="#how-it-works"
            className="border border-border hover:border-text-muted text-white px-8 py-4 rounded-xl text-lg font-semibold transition-all hover:bg-surface-2 flex items-center justify-center gap-2"
          >
            See How It Works
          </a>
        </motion.div>
        <motion.div variants={fadeInUp} className="mt-16 relative">
          <div className="glass rounded-2xl p-2 glow-primary">
            <div className="bg-surface rounded-xl overflow-hidden">
              <div className="flex items-center gap-2 px-4 py-3 border-b border-border">
                <div className="w-3 h-3 rounded-full bg-error" />
                <div className="w-3 h-3 rounded-full bg-warning" />
                <div className="w-3 h-3 rounded-full bg-success" />
                <span className="ml-4 text-xs text-text-muted">DocuChat AI — research-paper.pdf</span>
              </div>
              <div className="grid md:grid-cols-2 divide-x divide-border min-h-[300px]">
                <div className="p-6 flex flex-col justify-center items-center text-text-muted">
                  <FileText className="w-16 h-16 mb-4 opacity-30" />
                  <p className="text-sm">PDF Viewer</p>
                </div>
                <div className="p-6 flex flex-col">
                  <div className="flex-1 space-y-4">
                    <div className="flex justify-end"><div className="bg-primary/20 text-white px-4 py-2 rounded-xl rounded-br-sm text-sm max-w-[80%]">What are the key findings of this paper?</div></div>
                    <div className="flex justify-start"><div className="bg-surface-2 text-white px-4 py-2 rounded-xl rounded-bl-sm text-sm max-w-[80%]">The study found three key results: increased efficiency by 42% (Page 7), reduced costs by 28% (Page 12)... <span className="text-primary text-xs">(Pages 7, 12, 15)</span></div></div>
                  </div>
                  <div className="mt-4 flex gap-2">
                    <div className="flex-1 bg-surface-2 rounded-lg px-4 py-2 text-sm text-text-muted">Ask about your document...</div>
                    <div className="bg-primary rounded-lg px-4 py-2"><ArrowRight className="w-4 h-4 text-white" /></div>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </motion.div>
      </motion.div>
    </section>
  );
}

// ─── Features ───
const features = [
  { icon: MessageSquare, title: "AI-Powered Chat", desc: "Ask questions and get accurate answers directly from your documents with page citations." },
  { icon: Shield, title: "Document Isolation", desc: "Your documents are private and secure. No one else can access your files." },
  { icon: Zap, title: "Instant Processing", desc: "Upload a PDF and start chatting within seconds. Lightning-fast AI responses." },
  { icon: Star, title: "Source Citations", desc: "Every answer includes exact page numbers so you can verify the information." },
  { icon: Clock, title: "Chat History", desc: "Your conversations persist across sessions so you never lose context." },
  { icon: Upload, title: "50MB Support", desc: "Upload PDFs up to 50MB. Perfect for textbooks, research papers, and reports." },
];

function Features() {
  return (
    <section id="features" className="py-24 relative">
      <div className="max-w-7xl mx-auto px-6">
        <motion.div className="text-center mb-16" initial="hidden" whileInView="visible" viewport={{ once: true }} variants={stagger}>
          <motion.p variants={fadeInUp} className="text-primary font-semibold text-sm uppercase tracking-wider mb-3">Features</motion.p>
          <motion.h2 variants={fadeInUp} className="text-4xl md:text-5xl font-bold mb-4">Everything You Need</motion.h2>
          <motion.p variants={fadeInUp} className="text-text-muted text-lg max-w-2xl mx-auto">Powerful AI document assistant with enterprise-grade features, completely free.</motion.p>
        </motion.div>
        <motion.div className="grid md:grid-cols-2 lg:grid-cols-3 gap-6" initial="hidden" whileInView="visible" viewport={{ once: true }} variants={stagger}>
          {features.map((f, i) => (
            <motion.div key={i} variants={fadeInUp}
              className="group glass glass-hover rounded-2xl p-6 transition-all duration-300 hover:-translate-y-1"
            >
              <div className="w-12 h-12 bg-primary/15 rounded-xl flex items-center justify-center mb-4 group-hover:bg-primary/25 transition-colors">
                <f.icon className="w-6 h-6 text-primary" />
              </div>
              <h3 className="text-lg font-semibold mb-2">{f.title}</h3>
              <p className="text-text-muted text-sm leading-relaxed">{f.desc}</p>
            </motion.div>
          ))}
        </motion.div>
      </div>
    </section>
  );
}

// ─── How It Works ───
const steps = [
  { num: "01", title: "Upload PDF", desc: "Drag and drop or browse to upload your PDF document." },
  { num: "02", title: "AI Processes", desc: "Our AI reads, chunks, and indexes your document in seconds." },
  { num: "03", title: "Start Chatting", desc: "Ask any question and get cited answers instantly." },
];

function HowItWorks() {
  return (
    <section id="how-it-works" className="py-24 bg-surface/50">
      <div className="max-w-5xl mx-auto px-6">
        <motion.div className="text-center mb-16" initial="hidden" whileInView="visible" viewport={{ once: true }} variants={stagger}>
          <motion.p variants={fadeInUp} className="text-primary font-semibold text-sm uppercase tracking-wider mb-3">How It Works</motion.p>
          <motion.h2 variants={fadeInUp} className="text-4xl md:text-5xl font-bold mb-4">Three Simple Steps</motion.h2>
        </motion.div>
        <motion.div className="grid md:grid-cols-3 gap-8" initial="hidden" whileInView="visible" viewport={{ once: true }} variants={stagger}>
          {steps.map((s, i) => (
            <motion.div key={i} variants={fadeInUp} className="text-center relative">
              <div className="text-6xl font-black text-primary/10 mb-4">{s.num}</div>
              <h3 className="text-xl font-bold mb-2">{s.title}</h3>
              <p className="text-text-muted text-sm">{s.desc}</p>
              {i < steps.length - 1 && <ChevronRight className="hidden md:block absolute top-8 -right-4 w-8 h-8 text-border" />}
            </motion.div>
          ))}
        </motion.div>
      </div>
    </section>
  );
}

// ─── PDF Tools ───
const tools = [
  { icon: MessageSquare, title: "Chat with PDF", desc: "AI-powered Q&A with citations", tag: "Core" },
  { icon: FileText, title: "Summarize", desc: "Get a comprehensive summary", tag: "Core" },
  { icon: Merge, title: "Merge PDFs", desc: "Combine multiple PDFs into one", tag: "Tool" },
  { icon: Scissors, title: "Split PDF", desc: "Extract specific pages", tag: "Tool" },
  { icon: Minimize2, title: "Compress", desc: "Reduce PDF file size", tag: "Tool" },
  { icon: ScanLine, title: "OCR", desc: "Make scanned PDFs searchable", tag: "Tool" },
];

function PDFTools() {
  return (
    <section id="tools" className="py-24">
      <div className="max-w-7xl mx-auto px-6">
        <motion.div className="text-center mb-16" initial="hidden" whileInView="visible" viewport={{ once: true }} variants={stagger}>
          <motion.p variants={fadeInUp} className="text-primary font-semibold text-sm uppercase tracking-wider mb-3">PDF Tools</motion.p>
          <motion.h2 variants={fadeInUp} className="text-4xl md:text-5xl font-bold mb-4">All-in-One PDF Toolkit</motion.h2>
          <motion.p variants={fadeInUp} className="text-text-muted text-lg max-w-2xl mx-auto">More than just chat — a complete PDF processing suite.</motion.p>
        </motion.div>
        <motion.div className="grid md:grid-cols-2 lg:grid-cols-3 gap-6" initial="hidden" whileInView="visible" viewport={{ once: true }} variants={stagger}>
          {tools.map((t, i) => (
            <motion.div key={i} variants={fadeInUp}
              className="glass glass-hover rounded-2xl p-6 transition-all duration-300 hover:-translate-y-1 cursor-pointer"
            >
              <div className="flex items-center justify-between mb-4">
                <div className="w-12 h-12 bg-primary/15 rounded-xl flex items-center justify-center">
                  <t.icon className="w-6 h-6 text-primary" />
                </div>
                <span className={`text-xs px-3 py-1 rounded-full font-medium ${t.tag === 'Core' ? 'bg-primary/20 text-primary' : 'bg-surface-2 text-text-muted'}`}>{t.tag}</span>
              </div>
              <h3 className="text-lg font-semibold mb-1">{t.title}</h3>
              <p className="text-text-muted text-sm">{t.desc}</p>
            </motion.div>
          ))}
        </motion.div>
      </div>
    </section>
  );
}

// ─── Pricing ───
function Pricing() {
  return (
    <section id="pricing" className="py-24 bg-surface/50">
      <div className="max-w-5xl mx-auto px-6">
        <motion.div className="text-center mb-16" initial="hidden" whileInView="visible" viewport={{ once: true }} variants={stagger}>
          <motion.p variants={fadeInUp} className="text-primary font-semibold text-sm uppercase tracking-wider mb-3">Pricing</motion.p>
          <motion.h2 variants={fadeInUp} className="text-4xl md:text-5xl font-bold mb-4">Simple, Free Pricing</motion.h2>
        </motion.div>
        <motion.div className="grid md:grid-cols-2 gap-8 max-w-3xl mx-auto" initial="hidden" whileInView="visible" viewport={{ once: true }} variants={stagger}>
          <motion.div variants={fadeInUp} className="glass rounded-2xl p-8">
            <h3 className="text-xl font-bold mb-2">Free</h3>
            <p className="text-4xl font-extrabold mb-1">$0<span className="text-lg text-text-muted font-normal">/mo</span></p>
            <p className="text-text-muted text-sm mb-6">Perfect for getting started</p>
            <ul className="space-y-3 mb-8">
              {["50 messages/month", "10 PDF uploads", "100MB storage", "All PDF tools", "Chat with citations"].map((f, i) => (
                <li key={i} className="flex items-center gap-3 text-sm"><Check className="w-4 h-4 text-success flex-shrink-0" />{f}</li>
              ))}
            </ul>
            <Link href="/register" className="block w-full text-center border border-border hover:border-primary text-white px-6 py-3 rounded-xl font-semibold transition-all hover:bg-surface-2">Get Started</Link>
          </motion.div>
          <motion.div variants={fadeInUp} className="glass rounded-2xl p-8 border-2 border-primary relative">
            <div className="absolute -top-3 left-1/2 -translate-x-1/2 bg-primary text-white text-xs font-bold px-4 py-1 rounded-full">POPULAR</div>
            <h3 className="text-xl font-bold mb-2">Pro</h3>
            <p className="text-4xl font-extrabold mb-1">$9<span className="text-lg text-text-muted font-normal">/mo</span></p>
            <p className="text-text-muted text-sm mb-6">For power users</p>
            <ul className="space-y-3 mb-8">
              {["Unlimited messages", "Unlimited PDFs", "5GB storage", "Priority processing", "Advanced OCR", "API access"].map((f, i) => (
                <li key={i} className="flex items-center gap-3 text-sm"><Check className="w-4 h-4 text-primary flex-shrink-0" />{f}</li>
              ))}
            </ul>
            <Link href="/register" className="block w-full text-center bg-primary hover:bg-primary-hover text-white px-6 py-3 rounded-xl font-semibold transition-all glow-primary-sm">Coming Soon</Link>
          </motion.div>
        </motion.div>
      </div>
    </section>
  );
}

// ─── FAQ ───
const faqs = [
  { q: "How does DocuChat AI work?", a: "Upload a PDF, and our AI extracts, chunks, and indexes the text. When you ask a question, it retrieves relevant sections and generates an answer with page citations." },
  { q: "Is my data secure?", a: "Yes. Your documents are completely isolated — no other user can ever access them. We follow strict document isolation rules." },
  { q: "What types of PDFs are supported?", a: "We support text-based PDFs and scanned PDFs (via OCR). Files up to 50MB in size. English only for v1." },
  { q: "Can the AI answer questions not in the document?", a: "No. DocuChat AI only answers from your uploaded document. If the answer isn't found, it will tell you so." },
];

function FAQ() {
  const [open, setOpen] = useState<number | null>(null);
  return (
    <section className="py-24">
      <div className="max-w-3xl mx-auto px-6">
        <motion.div className="text-center mb-16" initial="hidden" whileInView="visible" viewport={{ once: true }} variants={stagger}>
          <motion.p variants={fadeInUp} className="text-primary font-semibold text-sm uppercase tracking-wider mb-3">FAQ</motion.p>
          <motion.h2 variants={fadeInUp} className="text-4xl font-bold">Frequently Asked Questions</motion.h2>
        </motion.div>
        <div className="space-y-3">
          {faqs.map((f, i) => (
            <motion.div key={i} initial={{ opacity: 0, y: 10 }} whileInView={{ opacity: 1, y: 0 }} viewport={{ once: true }} transition={{ delay: i * 0.1 }}
              className="glass rounded-xl overflow-hidden"
            >
              <button className="w-full px-6 py-4 flex items-center justify-between text-left" onClick={() => setOpen(open === i ? null : i)}>
                <span className="font-medium">{f.q}</span>
                <ChevronRight className={`w-5 h-5 text-text-muted transition-transform ${open === i ? 'rotate-90' : ''}`} />
              </button>
              {open === i && <div className="px-6 pb-4 text-text-muted text-sm leading-relaxed">{f.a}</div>}
            </motion.div>
          ))}
        </div>
      </div>
    </section>
  );
}

// ─── Footer ───
function Footer() {
  return (
    <footer className="border-t border-border py-12">
      <div className="max-w-7xl mx-auto px-6 flex flex-col md:flex-row items-center justify-between gap-4">
        <div className="flex items-center gap-2">
          <div className="w-8 h-8 bg-primary rounded-lg flex items-center justify-center">
            <FileText className="w-4 h-4 text-white" />
          </div>
          <span className="font-bold">DocuChat<span className="text-primary">.AI</span></span>
        </div>
        <p className="text-text-muted text-sm">© 2026 DocuChat AI. All rights reserved.</p>
        <div className="flex items-center gap-6">
          <a href="#" className="text-text-muted hover:text-white text-sm transition-colors">Privacy</a>
          <a href="#" className="text-text-muted hover:text-white text-sm transition-colors">Terms</a>
          <a href="#" className="text-text-muted hover:text-white text-sm transition-colors">Contact</a>
        </div>
      </div>
    </footer>
  );
}

// ─── CTA ───
function CTA() {
  return (
    <section className="py-24 bg-surface/50">
      <div className="max-w-4xl mx-auto px-6 text-center">
        <motion.div initial="hidden" whileInView="visible" viewport={{ once: true }} variants={stagger}>
          <motion.h2 variants={fadeInUp} className="text-4xl md:text-5xl font-bold mb-4">Ready to Chat with Your PDFs?</motion.h2>
          <motion.p variants={fadeInUp} className="text-text-muted text-lg mb-8">Join thousands of students and professionals using DocuChat AI.</motion.p>
          <motion.div variants={fadeInUp}>
            <Link href="/register" className="inline-flex items-center gap-2 bg-primary hover:bg-primary-hover text-white px-8 py-4 rounded-xl text-lg font-semibold transition-all hover:shadow-xl hover:shadow-primary/30 animate-pulse-glow">
              Get Started for Free <ArrowRight className="w-5 h-5" />
            </Link>
          </motion.div>
        </motion.div>
      </div>
    </section>
  );
}

// ─── Landing Page ───
export default function LandingPage() {
  return (
    <main className="min-h-screen bg-background">
      <Navbar />
      <Hero />
      <Features />
      <HowItWorks />
      <PDFTools />
      <Pricing />
      <FAQ />
      <CTA />
      <Footer />
    </main>
  );
}
