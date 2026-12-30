import React, { useState } from "react";
import { zodResolver } from "@hookform/resolvers/zod";
import { motion } from "framer-motion";
import { ArrowRight, CheckCircle2, KeyRound, Mail } from "lucide-react";
import { useForm } from "react-hook-form";
import { Link, useNavigate } from "react-router-dom";
import { z } from "zod";
import { BrandLogo } from "@/components/layout/AppShell";
import { ResearchNetworkCanvas } from "@/components/visuals/ResearchNetworkCanvas";
import { Button, Card } from "@/components/ui/primitives";
import { useAuth } from "@/context/AuthContext";
import { api, getApiErrorMessage } from "@/lib/api";

const loginSchema = z.object({
  email: z.string().email("Enter a valid email address."),
  password: z.string().min(1, "Password is required."),
});

const registerSchema = z.object({
  full_name: z.string().min(2, "Full name must be at least 2 characters."),
  email: z.string().email("Enter a valid email address."),
  institution: z.string().optional(),
  password: z.string().min(8, "Password must be at least 8 characters."),
});

function AuthFrame({ title, subtitle, children }: { title: string; subtitle: string; children: React.ReactNode }) {
  return (
    <div className="relative grid min-h-screen bg-[#F8FAFC] lg:grid-cols-12">
      <div className="relative hidden flex-col justify-between overflow-hidden bg-navy-950 p-10 text-white lg:col-span-5 lg:flex">
        <ResearchNetworkCanvas className="absolute inset-0 opacity-40" />
        <div className="relative z-10">
          <Link to="/" className="inline-block rounded-xl bg-white/95 px-3 py-2">
            <BrandLogo />
          </Link>
          <h2 className="mt-10 text-3xl font-bold leading-tight tracking-tight">
            Rigorous, traceable research synthesis powered by specialised agents.
          </h2>
          <p className="mt-4 text-sm text-slate-300">
            Search OpenAlex, Crossref, and arXiv directly, ingest your own PDFs with page numbers, verify every citation claim, and review suggested gaps before exporting.
          </p>
        </div>
        <div className="relative z-10 overflow-hidden rounded-2xl border border-white/10 bg-white/5 p-1.5 backdrop-blur">
          <img
            src="/assets/hero-research-graph.jpg"
            alt="Research graph preview"
            className="h-44 w-full rounded-xl object-cover opacity-90"
          />
        </div>
      </div>

      <div className="flex items-center justify-center p-6 lg:col-span-7">
        <motion.div
          initial={{ opacity: 0, y: 14 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.35 }}
          className="w-full max-w-md"
        >
          <div className="mb-6 lg:hidden">
            <Link to="/">
              <BrandLogo />
            </Link>
          </div>
          <Card className="p-8">
            <h1 className="text-2xl font-bold tracking-tight text-navy-900">{title}</h1>
            <p className="mt-1.5 text-sm text-slate-500">{subtitle}</p>
            <div className="mt-6">{children}</div>
          </Card>
        </motion.div>
      </div>
    </div>
  );
}

export function LoginPage() {
  const { login } = useAuth();
  const navigate = useNavigate();
  const [error, setError] = useState<string | null>(null);
  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<z.infer<typeof loginSchema>>({ resolver: zodResolver(loginSchema) });

  const onSubmit = async (vals: z.infer<typeof loginSchema>) => {
    setError(null);
    try {
      await login(vals.email, vals.password);
      navigate("/dashboard");
    } catch (err) {
      setError(getApiErrorMessage(err));
    }
  };

  return (
    <AuthFrame title="Welcome back" subtitle="Sign in to access your research workspace and paper library.">
      <form noValidate onSubmit={handleSubmit(onSubmit)} className="space-y-4">
        {error && (
          <div className="rounded-xl border border-rose-200 bg-rose-50 px-3.5 py-2.5 text-xs font-medium text-rose-700">
            {error}
          </div>
        )}
        <div>
          <label className="mb-1.5 block text-xs font-semibold text-navy-900">Email address</label>
          <input
            type="email"
            {...register("email")}
            placeholder="you@university.edu"
            className="w-full rounded-xl border border-slate-200 px-3.5 py-2.5 text-sm focus:border-academic-500 focus:outline-none focus:ring-2 focus:ring-academic-500/20"
          />
          {errors.email && <p className="mt-1 text-xs text-rose-600">{errors.email.message}</p>}
        </div>
        <div>
          <div className="mb-1.5 flex items-center justify-between">
            <label className="text-xs font-semibold text-navy-900">Password</label>
            <Link to="/forgot-password" className="text-xs font-medium text-academic-600 hover:underline">
              Forgot password?
            </Link>
          </div>
          <input
            type="password"
            {...register("password")}
            placeholder="••••••••"
            className="w-full rounded-xl border border-slate-200 px-3.5 py-2.5 text-sm focus:border-academic-500 focus:outline-none focus:ring-2 focus:ring-academic-500/20"
          />
          {errors.password && <p className="mt-1 text-xs text-rose-600">{errors.password.message}</p>}
        </div>
        <Button type="submit" className="w-full" disabled={isSubmitting}>
          {isSubmitting ? "Signing in..." : "Sign in"} <ArrowRight className="h-4 w-4" />
        </Button>
      </form>
      <p className="mt-5 text-center text-xs text-slate-500">
        New to ResearchPilot AI?{" "}
        <Link to="/register" className="font-semibold text-academic-600 hover:underline">
          Create an account
        </Link>
      </p>
    </AuthFrame>
  );
}

export function RegisterPage() {
  const { register: signup } = useAuth();
  const navigate = useNavigate();
  const [error, setError] = useState<string | null>(null);
  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<z.infer<typeof registerSchema>>({ resolver: zodResolver(registerSchema) });

  const onSubmit = async (vals: z.infer<typeof registerSchema>) => {
    setError(null);
    try {
      await signup(vals);
      navigate("/dashboard");
    } catch (err) {
      setError(getApiErrorMessage(err));
    }
  };

  return (
    <AuthFrame title="Create account" subtitle="Set up your personal academic research intelligence workspace.">
      <form noValidate onSubmit={handleSubmit(onSubmit)} className="space-y-4">
        {error && (
          <div className="rounded-xl border border-rose-200 bg-rose-50 px-3.5 py-2.5 text-xs font-medium text-rose-700">
            {error}
          </div>
        )}
        <div>
          <label className="mb-1.5 block text-xs font-semibold text-navy-900">Full name</label>
          <input
            {...register("full_name")}
            placeholder="Dr. A. Researcher"
            className="w-full rounded-xl border border-slate-200 px-3.5 py-2.5 text-sm focus:border-academic-500 focus:outline-none focus:ring-2 focus:ring-academic-500/20"
          />
          {errors.full_name && <p className="mt-1 text-xs text-rose-600">{errors.full_name.message}</p>}
        </div>
        <div>
          <label className="mb-1.5 block text-xs font-semibold text-navy-900">Email address</label>
          <input
            type="email"
            {...register("email")}
            placeholder="you@university.edu"
            className="w-full rounded-xl border border-slate-200 px-3.5 py-2.5 text-sm focus:border-academic-500 focus:outline-none focus:ring-2 focus:ring-academic-500/20"
          />
          {errors.email && <p className="mt-1 text-xs text-rose-600">{errors.email.message}</p>}
        </div>
        <div>
          <label className="mb-1.5 block text-xs font-semibold text-navy-900">Institution (optional)</label>
          <input
            {...register("institution")}
            placeholder="University / Research Lab"
            className="w-full rounded-xl border border-slate-200 px-3.5 py-2.5 text-sm focus:border-academic-500 focus:outline-none focus:ring-2 focus:ring-academic-500/20"
          />
        </div>
        <div>
          <label className="mb-1.5 block text-xs font-semibold text-navy-900">Password</label>
          <input
            type="password"
            {...register("password")}
            placeholder="Minimum 8 characters"
            className="w-full rounded-xl border border-slate-200 px-3.5 py-2.5 text-sm focus:border-academic-500 focus:outline-none focus:ring-2 focus:ring-academic-500/20"
          />
          {errors.password && <p className="mt-1 text-xs text-rose-600">{errors.password.message}</p>}
        </div>
        <Button type="submit" className="w-full" disabled={isSubmitting}>
          {isSubmitting ? "Creating workspace..." : "Create Account"} <ArrowRight className="h-4 w-4" />
        </Button>
      </form>
      <p className="mt-5 text-center text-xs text-slate-500">
        Already registered?{" "}
        <Link to="/login" className="font-semibold text-academic-600 hover:underline">
          Sign in
        </Link>
      </p>
    </AuthFrame>
  );
}

export function ForgotPasswordPage() {
  const [email, setEmail] = useState("");
  const [result, setResult] = useState<{ message: string; token?: string | null } | null>(null);
  const [error, setError] = useState<string | null>(null);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    try {
      const { data } = await api.post("/auth/forgot-password", { email });
      setResult({ message: data.message, token: data.reset_token_preview });
    } catch (err) {
      setError(getApiErrorMessage(err));
    }
  };

  return (
    <AuthFrame title="Reset password" subtitle="Generate a password reset token for your account.">
      <form onSubmit={handleSubmit} className="space-y-4">
        {error && <div className="rounded-xl bg-rose-50 px-3 py-2 text-xs text-rose-700">{error}</div>}
        {result && (
          <div className="rounded-xl border border-emerald-200 bg-emerald-50 p-3 text-xs text-emerald-800 space-y-2">
            <div className="flex items-start gap-2">
              <CheckCircle2 className="h-4 w-4 shrink-0 mt-0.5" />
              <span>{result.message}</span>
            </div>
            {result.token && (
              <div className="rounded-lg bg-white p-2 font-mono text-[11px] break-all border border-emerald-200">
                Dev reset token: {result.token}
              </div>
            )}
            <Link to="/reset-password" className="inline-flex font-semibold underline">
              Proceed to Reset Password →
            </Link>
          </div>
        )}
        <div>
          <label className="mb-1.5 block text-xs font-semibold text-navy-900">Account email</label>
          <div className="relative">
            <Mail className="absolute left-3 top-3 h-4 w-4 text-slate-400" />
            <input
              type="email"
              required
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="you@university.edu"
              className="w-full rounded-xl border border-slate-200 pl-9 pr-3.5 py-2.5 text-sm focus:border-academic-500 focus:outline-none"
            />
          </div>
        </div>
        <Button type="submit" className="w-full">
          Request Reset Token
        </Button>
      </form>
      <p className="mt-5 text-center text-xs text-slate-500">
        <Link to="/login" className="font-semibold text-academic-600 hover:underline">
          Back to sign in
        </Link>
      </p>
    </AuthFrame>
  );
}

export function ResetPasswordPage() {
  const [token, setToken] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [done, setDone] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    try {
      const { data } = await api.post("/auth/reset-password", { token, new_password: newPassword });
      setDone(data.message);
    } catch (err) {
      setError(getApiErrorMessage(err));
    }
  };

  return (
    <AuthFrame title="Set new password" subtitle="Paste your reset token and choose a strong password.">
      <form onSubmit={handleSubmit} className="space-y-4">
        {error && <div className="rounded-xl bg-rose-50 px-3 py-2 text-xs text-rose-700">{error}</div>}
        {done && (
          <div className="rounded-xl border border-emerald-200 bg-emerald-50 p-3 text-xs text-emerald-800">
            {done}{" "}
            <Link to="/login" className="font-semibold underline">
              Sign in now
            </Link>
          </div>
        )}
        <div>
          <label className="mb-1.5 block text-xs font-semibold text-navy-900">Reset token</label>
          <div className="relative">
            <KeyRound className="absolute left-3 top-3 h-4 w-4 text-slate-400" />
            <input
              required
              value={token}
              onChange={(e) => setToken(e.target.value)}
              className="w-full rounded-xl border border-slate-200 pl-9 pr-3.5 py-2.5 text-sm font-mono focus:border-academic-500 focus:outline-none"
            />
          </div>
        </div>
        <div>
          <label className="mb-1.5 block text-xs font-semibold text-navy-900">New password</label>
          <input
            type="password"
            minLength={8}
            required
            value={newPassword}
            onChange={(e) => setNewPassword(e.target.value)}
            className="w-full rounded-xl border border-slate-200 px-3.5 py-2.5 text-sm focus:border-academic-500 focus:outline-none"
          />
        </div>
        <Button type="submit" className="w-full">
          Update Password
        </Button>
      </form>
    </AuthFrame>
  );
}
