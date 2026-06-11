"use client";

import { useEffect, useState } from "react";
import { useRouter, usePathname } from "next/navigation";
import Link from "next/link";
import { motion, AnimatePresence } from "framer-motion";
import {
  FileText, MessageSquare, Wrench, Upload, LogOut,
  ChevronLeft, ChevronRight, User, Menu, X, Plus
} from "lucide-react";
import { useAuthStore } from "@/store/authStore";

const navItems = [
  { href: "/app", icon: FileText, label: "Documents" },
  { href: "/app/chat", icon: MessageSquare, label: "Chat" },
  { href: "/app/tools", icon: Wrench, label: "PDF Tools" },
];

export default function AppLayout({ children }: { children: React.ReactNode }) {
  const router = useRouter();
  const pathname = usePathname();
  const { user, isAuthenticated, fetchProfile, logout } = useAuthStore();
  const [sidebarOpen, setSidebarOpen] = useState(true);
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);

  useEffect(() => {
    if (!isAuthenticated) {
      router.push("/login");
      return;
    }
    fetchProfile();
  }, [isAuthenticated]);

  return (
    <div className="min-h-screen bg-background flex">
      {/* Desktop Sidebar */}
      <motion.aside
        className="hidden md:flex flex-col border-r border-border bg-surface h-screen sticky top-0"
        animate={{ width: sidebarOpen ? 256 : 72 }}
        transition={{ duration: 0.2 }}
      >
        {/* Logo */}
        <div className="flex items-center justify-between px-4 py-5 border-b border-border">
          {sidebarOpen && (
            <Link href="/app" className="flex items-center gap-2">
              <div className="w-8 h-8 bg-primary rounded-lg flex items-center justify-center flex-shrink-0">
                <FileText className="w-4 h-4 text-white" />
              </div>
              <span className="font-bold text-sm">DocuChat<span className="text-primary">.AI</span></span>
            </Link>
          )}
          <button
            onClick={() => setSidebarOpen(!sidebarOpen)}
            className="w-8 h-8 flex items-center justify-center rounded-lg hover:bg-surface-2 transition-colors text-text-muted"
          >
            {sidebarOpen ? <ChevronLeft className="w-4 h-4" /> : <ChevronRight className="w-4 h-4" />}
          </button>
        </div>

        {/* Upload Button */}
        <div className="px-3 py-4">
          <Link
            href="/app?upload=true"
            className={`flex items-center gap-3 bg-primary hover:bg-primary-hover text-white rounded-lg transition-all font-medium ${
              sidebarOpen ? 'px-4 py-2.5 text-sm' : 'px-0 py-2.5 justify-center'
            }`}
          >
            <Plus className="w-4 h-4 flex-shrink-0" />
            {sidebarOpen && "Upload PDF"}
          </Link>
        </div>

        {/* Nav Items */}
        <nav className="flex-1 px-3 space-y-1">
          {navItems.map((item) => {
            const isActive = pathname === item.href || (item.href !== '/app' && pathname.startsWith(item.href));
            return (
              <Link key={item.href} href={item.href}
                className={`flex items-center gap-3 rounded-lg transition-all ${
                  sidebarOpen ? 'px-4 py-2.5' : 'px-0 py-2.5 justify-center'
                } ${isActive
                  ? 'bg-primary/15 text-primary'
                  : 'text-text-muted hover:text-white hover:bg-surface-2'
                }`}
              >
                <item.icon className="w-5 h-5 flex-shrink-0" />
                {sidebarOpen && <span className="text-sm font-medium">{item.label}</span>}
              </Link>
            );
          })}
        </nav>

        {/* User Profile */}
        <div className="border-t border-border p-3">
          <div className={`flex items-center gap-3 ${sidebarOpen ? '' : 'justify-center'}`}>
            <div className="w-8 h-8 bg-primary/20 rounded-full flex items-center justify-center flex-shrink-0">
              <User className="w-4 h-4 text-primary" />
            </div>
            {sidebarOpen && (
              <div className="flex-1 min-w-0">
                <p className="text-sm font-medium truncate">{user?.full_name || user?.email}</p>
                <p className="text-xs text-text-muted">{user?.plan === 'pro' ? 'Pro' : 'Free'} • {user?.monthly_messages || 0}/50 msgs</p>
              </div>
            )}
            {sidebarOpen && (
              <button onClick={logout} className="text-text-muted hover:text-error transition-colors" title="Log out">
                <LogOut className="w-4 h-4" />
              </button>
            )}
          </div>
        </div>
      </motion.aside>

      {/* Mobile Header */}
      <div className="md:hidden fixed top-0 w-full z-50 glass border-b border-border">
        <div className="flex items-center justify-between px-4 py-3">
          <button onClick={() => setMobileMenuOpen(true)} className="text-white">
            <Menu className="w-6 h-6" />
          </button>
          <Link href="/app" className="flex items-center gap-2">
            <div className="w-7 h-7 bg-primary rounded-lg flex items-center justify-center">
              <FileText className="w-3.5 h-3.5 text-white" />
            </div>
            <span className="font-bold text-sm">DocuChat<span className="text-primary">.AI</span></span>
          </Link>
          <Link href="/app?upload=true" className="text-primary"><Upload className="w-5 h-5" /></Link>
        </div>
      </div>

      {/* Mobile Sidebar Overlay */}
      <AnimatePresence>
        {mobileMenuOpen && (
          <>
            <motion.div
              initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }}
              className="md:hidden fixed inset-0 bg-black/60 z-50"
              onClick={() => setMobileMenuOpen(false)}
            />
            <motion.div
              initial={{ x: -280 }} animate={{ x: 0 }} exit={{ x: -280 }}
              className="md:hidden fixed left-0 top-0 bottom-0 w-72 bg-surface z-50 flex flex-col border-r border-border"
            >
              <div className="flex items-center justify-between px-4 py-5 border-b border-border">
                <span className="font-bold">DocuChat<span className="text-primary">.AI</span></span>
                <button onClick={() => setMobileMenuOpen(false)} className="text-text-muted"><X className="w-5 h-5" /></button>
              </div>
              <nav className="flex-1 px-3 py-4 space-y-1">
                {navItems.map((item) => {
                  const isActive = pathname === item.href;
                  return (
                    <Link key={item.href} href={item.href} onClick={() => setMobileMenuOpen(false)}
                      className={`flex items-center gap-3 px-4 py-2.5 rounded-lg text-sm font-medium ${
                        isActive ? 'bg-primary/15 text-primary' : 'text-text-muted hover:text-white hover:bg-surface-2'
                      }`}
                    >
                      <item.icon className="w-5 h-5" />{item.label}
                    </Link>
                  );
                })}
              </nav>
              <div className="border-t border-border p-4">
                <button onClick={logout} className="flex items-center gap-3 text-text-muted hover:text-error text-sm w-full">
                  <LogOut className="w-4 h-4" />Log Out
                </button>
              </div>
            </motion.div>
          </>
        )}
      </AnimatePresence>

      {/* Main Content */}
      <main className="flex-1 md:overflow-auto mt-14 md:mt-0">
        <motion.div
          key={pathname}
          initial={{ opacity: 0, y: 8 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.3 }}
        >
          {children}
        </motion.div>
      </main>
    </div>
  );
}
