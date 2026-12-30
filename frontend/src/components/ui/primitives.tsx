import React from "react";
import { motion } from "framer-motion";
import { cn } from "@/lib/utils";

export function Button({
  className,
  variant = "primary",
  size = "md",
  ...props
}: React.ButtonHTMLAttributes<HTMLButtonElement> & {
  variant?: "primary" | "secondary" | "outline" | "ghost" | "danger";
  size?: "sm" | "md" | "lg";
}) {
  const variants = {
    primary:
      "rp-glow-btn bg-gradient-to-r from-indigo-600 via-indigo-500 to-sky-500 text-white font-semibold shadow-[0_4px_18px_rgba(79,70,229,0.38)] hover:brightness-110",
    secondary:
      "rp-glow-btn bg-gradient-to-r from-sky-600 to-emerald-500 text-white font-semibold shadow-[0_4px_16px_rgba(14,165,233,0.32)] hover:brightness-110",
    outline:
      "border border-slate-500/40 bg-slate-900/55 text-slate-100 backdrop-blur-md hover:border-indigo-400/70 hover:bg-indigo-500/15",
    ghost:
      "text-slate-300 hover:text-white hover:bg-white/10",
    danger:
      "bg-gradient-to-r from-rose-600 to-pink-600 text-white shadow-[0_4px_14px_rgba(244,63,94,0.35)] hover:brightness-110",
  };
  const sizes = {
    sm: "h-8 px-3 text-xs rounded-xl gap-1.5",
    md: "h-10 px-4 text-sm rounded-xl gap-2",
    lg: "h-12 px-6 text-sm font-semibold rounded-2xl gap-2",
  };
  return (
    <button
      className={cn(
        "inline-flex items-center justify-center font-semibold transition-all duration-200 focus:outline-none focus:ring-2 focus:ring-indigo-400/45 disabled:opacity-45 disabled:cursor-not-allowed active:scale-[0.98]",
        variants[variant],
        sizes[size],
        className
      )}
      {...props}
    />
  );
}

export function Card({
  className,
  children,
  ...props
}: React.HTMLAttributes<HTMLDivElement>) {
  return (
    <div className={cn("rp-glow-card rounded-2xl", className)} {...props}>
      {children}
    </div>
  );
}

export function Badge({
  children,
  variant = "slate",
  className,
}: {
  children: React.ReactNode;
  variant?: "slate" | "blue" | "emerald" | "amber" | "rose" | "navy";
  className?: string;
}) {
  const styles = {
    slate: "bg-slate-700/50 text-slate-200 border-slate-500/35",
    blue: "bg-indigo-500/18 text-indigo-200 border-indigo-400/40",
    emerald: "bg-emerald-500/16 text-emerald-200 border-emerald-400/40",
    amber: "bg-amber-500/16 text-amber-200 border-amber-400/40",
    rose: "bg-rose-500/16 text-rose-200 border-rose-400/40",
    navy: "bg-sky-500/16 text-sky-200 border-sky-400/35",
  };
  return (
    <span
      className={cn(
        "inline-flex items-center gap-1 rounded-full border px-2.5 py-0.5 text-[11px] font-semibold tracking-tight whitespace-nowrap",
        styles[variant],
        className
      )}
    >
      {children}
    </span>
  );
}

export function PageTransition({
  children,
  className,
}: {
  children: React.ReactNode;
  className?: string;
}) {
  return (
    <motion.div
      initial={{ opacity: 0, y: 12 }}
      animate={{ opacity: 1, y: 0 }}
      exit={{ opacity: 0, y: -8 }}
      transition={{ duration: 0.28, ease: [0.22, 1, 0.36, 1] }}
      className={className}
    >
      {children}
    </motion.div>
  );
}

export function EmptyState({
  icon,
  title,
  description,
  action,
}: {
  icon: React.ReactNode;
  title: string;
  description: string;
  action?: React.ReactNode;
}) {
  return (
    <div className="rp-glow-card flex flex-col items-center justify-center rounded-2xl border border-dashed border-slate-500/40 px-6 py-14 text-center">
      <div className="animate-pulse-glow mb-4 flex h-12 w-12 items-center justify-center rounded-2xl border border-indigo-400/40 bg-indigo-500/15 text-indigo-200">
        {icon}
      </div>
      <h3 className="text-base font-bold text-white">{title}</h3>
      <p className="mt-1.5 max-w-md text-sm text-slate-300">{description}</p>
      {action && <div className="mt-5">{action}</div>}
    </div>
  );
}
