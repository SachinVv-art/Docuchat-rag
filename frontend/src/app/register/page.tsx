"use client";

import { useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { motion } from "framer-motion";
import { FileText, Eye, EyeOff, Loader2 } from "lucide-react";
import { useAuthStore } from "@/store/authStore";

export default function RegisterPage() {
  const router = useRouter();
  const { register, isLoading, error, clearError } = useAuthStore();
  const [fullName, setFullName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [passwordConfirm, setPasswordConfirm] = useState("");
  const [showPassword, setShowPassword] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (password !== passwordConfirm) return;
    try {
      await register(email, fullName, password, passwordConfirm);
      router.push("/app");
    } catch {}
  };

  return (
    <div className="min-h-screen bg-background flex items-center justify-center px-4 py-8">
      <div className="absolute inset-0 bg-grid opacity-10" />
      <div className="absolute top-1/3 right-1/3 w-96 h-96 bg-primary/5 rounded-full blur-[128px]" />
      <motion.div
        initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.5 }}
        className="relative z-10 w-full max-w-md"
      >
        <div className="text-center mb-8">
          <Link href="/" className="inline-flex items-center gap-2 mb-6">
            <div className="w-10 h-10 bg-primary rounded-xl flex items-center justify-center">
              <FileText className="w-5 h-5 text-white" />
            </div>
            <span className="text-2xl font-bold">DocuChat<span className="text-primary">.AI</span></span>
          </Link>
          <h1 className="text-3xl font-bold mb-2">Create Account</h1>
          <p className="text-text-muted">Start chatting with your PDFs for free</p>
        </div>

        <div className="glass rounded-2xl p-8">
          {error && (
            <div className="bg-error/10 border border-error/30 text-error rounded-lg px-4 py-3 mb-6 text-sm">
              {error}
            </div>
          )}

          <form onSubmit={handleSubmit} className="space-y-4">
            <div>
              <label className="block text-sm font-medium mb-2">Full Name</label>
              <input
                id="register-name" type="text" value={fullName}
                onChange={(e) => { setFullName(e.target.value); clearError(); }}
                className="w-full bg-surface border border-border rounded-lg px-4 py-3 text-white focus:border-primary focus:outline-none focus:ring-1 focus:ring-primary/50 transition-colors"
                placeholder="John Doe" required
              />
            </div>
            <div>
              <label className="block text-sm font-medium mb-2">Email</label>
              <input
                id="register-email" type="email" value={email}
                onChange={(e) => { setEmail(e.target.value); clearError(); }}
                className="w-full bg-surface border border-border rounded-lg px-4 py-3 text-white focus:border-primary focus:outline-none focus:ring-1 focus:ring-primary/50 transition-colors"
                placeholder="you@example.com" required
              />
            </div>
            <div>
              <label className="block text-sm font-medium mb-2">Password</label>
              <div className="relative">
                <input
                  id="register-password" type={showPassword ? "text" : "password"} value={password}
                  onChange={(e) => { setPassword(e.target.value); clearError(); }}
                  className="w-full bg-surface border border-border rounded-lg px-4 py-3 pr-12 text-white focus:border-primary focus:outline-none focus:ring-1 focus:ring-primary/50 transition-colors"
                  placeholder="••••••••" required minLength={8}
                />
                <button type="button" onClick={() => setShowPassword(!showPassword)}
                  className="absolute right-3 top-1/2 -translate-y-1/2 text-text-muted hover:text-white transition-colors"
                >
                  {showPassword ? <EyeOff className="w-5 h-5" /> : <Eye className="w-5 h-5" />}
                </button>
              </div>
            </div>
            <div>
              <label className="block text-sm font-medium mb-2">Confirm Password</label>
              <input
                id="register-password-confirm" type="password" value={passwordConfirm}
                onChange={(e) => { setPasswordConfirm(e.target.value); clearError(); }}
                className={`w-full bg-surface border rounded-lg px-4 py-3 text-white focus:outline-none focus:ring-1 transition-colors ${
                  passwordConfirm && password !== passwordConfirm ? 'border-error focus:border-error focus:ring-error/50' : 'border-border focus:border-primary focus:ring-primary/50'
                }`}
                placeholder="••••••••" required
              />
              {passwordConfirm && password !== passwordConfirm && (
                <p className="text-error text-xs mt-1">Passwords do not match</p>
              )}
            </div>
            <button
              id="register-submit" type="submit" disabled={isLoading || (!!passwordConfirm && password !== passwordConfirm)}
              className="w-full bg-primary hover:bg-primary-hover disabled:opacity-50 text-white py-3 rounded-lg font-semibold transition-all flex items-center justify-center gap-2 mt-2"
            >
              {isLoading ? <><Loader2 className="w-5 h-5 animate-spin" /> Creating account...</> : "Create Account"}
            </button>
          </form>

          <p className="text-center text-text-muted text-sm mt-6">
            Already have an account?{" "}
            <Link href="/login" className="text-primary hover:text-primary-hover font-medium transition-colors">Log In</Link>
          </p>
        </div>
      </motion.div>
    </div>
  );
}
