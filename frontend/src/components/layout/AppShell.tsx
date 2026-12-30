import React, { useEffect, useState } from "react";
import { AnimatePresence, motion } from "framer-motion";
import {
  BarChart3,
  BookOpen,
  Bot,
  ChevronDown,
  Compass,
  FileOutput,
  FolderKanban,
  GitCompare,
  Layers,
  LayoutDashboard,
  LogOut,
  Menu,
  Network,
  PenTool,
  Search,
  Settings,
  Sparkles,
  X,
} from "lucide-react";
import { Link, NavLink, useLocation, useNavigate } from "react-router-dom";
import { useAuth } from "@/context/AuthContext";
import { useProject } from "@/context/ProjectContext";
import { cn } from "@/lib/utils";

const NAV_ITEMS = [
  { to: "/dashboard", label: "Dashboard", icon: LayoutDashboard },
  { to: "/samples", label: "Samples", icon: Layers },
  { to: "/workspace", label: "Workspace", icon: Compass },
  { to: "/copilot", label: "Copilot", icon: Bot },
  { to: "/library", label: "Library", icon: BookOpen },
  { to: "/compare", label: "Compare", icon: GitCompare },
  { to: "/gaps", label: "Gaps", icon: Sparkles },
  { to: "/graph", label: "Graph", icon: Network },
  { to: "/editor", label: "Editor", icon: PenTool },
  { to: "/analytics", label: "Analytics", icon: BarChart3 },
  { to: "/reports", label: "Reports", icon: FileOutput },
];

export function BrandLogo({ className }: { className?: string }) {
  return (
    <div className={cn("flex items-center gap-2.5", className)}>
      <div className="animate-pulse-glow flex h-9 w-9 items-center justify-center rounded-xl border border-indigo-400/50 bg-gradient-to-br from-indigo-500/35 to-sky-500/25 text-indigo-100">
        <svg viewBox="0 0 24 24" className="h-5 w-5" fill="none" stroke="currentColor" strokeWidth="2">
          <circle cx="12" cy="12" r="9" className="opacity-45" />
          <path d="M12 3v4M12 17v4M3 12h4M17 12h4" strokeLinecap="round" />
          <polygon points="10,10 16,8 14,14 8,16" fill="currentColor" className="text-sky-300" stroke="none" />
        </svg>
      </div>
      <div className="leading-tight">
        <span className="block text-sm font-extrabold tracking-tight text-white">
          ResearchPilot <span className="text-indigo-300">AI</span>
        </span>
        <span className="hidden text-[10px] font-medium text-slate-400 sm:block">
          Multi-Agent Intelligence
        </span>
      </div>
    </div>
  );
}

export function AppShell({ children }: { children: React.ReactNode }) {
  const { user, logout } = useAuth();
  const { projects, activeProject, activeProjectId, setActiveProjectId } = useProject();
  const location = useLocation();
  const navigate = useNavigate();

  const [mobileOpen, setMobileOpen] = useState(false);
  const [profileOpen, setProfileOpen] = useState(false);
  const [paletteOpen, setPaletteOpen] = useState(false);
  const [paletteQuery, setPaletteQuery] = useState("");

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === "k") {
        e.preventDefault();
        setPaletteOpen((v) => !v);
      } else if (e.key === "Escape") {
        setPaletteOpen(false);
        setProfileOpen(false);
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, []);

  useEffect(() => {
    setMobileOpen(false);
    setProfileOpen(false);
  }, [location.pathname]);

  const filteredRoutes = NAV_ITEMS.filter((i) =>
    i.label.toLowerCase().includes(paletteQuery.toLowerCase())
  );

  const initials = (user?.full_name || "R")
    .split(" ")
    .map((p) => p[0])
    .join("")
    .slice(0, 2)
    .toUpperCase();

  return (
    <div className="min-h-screen bg-transparent text-sky-50">
      {/* Persistent Top Horizontal Navigation Bar */}
      <header className="glass-nav sticky top-0 z-40 border-b border-slate-200/85">
        <div className="mx-auto flex h-16 max-w-[1480px] items-center justify-between gap-3 px-4 sm:px-6">
          {/* Brand */}
          <Link to="/dashboard" className="shrink-0 focus:outline-none">
            <BrandLogo />
          </Link>

          {/* Center Horizontal Nav Links with Glowing Animated Pill */}
          <nav
            aria-label="Primary navigation"
            className="hidden items-center gap-0.5 rounded-2xl border border-slate-500/25 bg-slate-900/65 p-1 backdrop-blur-md xl:flex"
          >
            {NAV_ITEMS.map(({ to, label, icon: Icon }) => {
              const isActive = location.pathname === to || location.pathname.startsWith(`${to}/`);
              return (
                <NavLink
                  key={to}
                  to={to}
                  className={cn(
                    "relative flex items-center gap-1.5 rounded-xl px-2.5 py-1.5 text-xs font-semibold transition-all duration-200",
                    isActive ? "text-white" : "text-slate-300 hover:text-white"
                  )}
                >
                  {isActive && (
                    <motion.span
                      layoutId="topNavActivePill"
                      transition={{ type: "spring", stiffness: 420, damping: 32 }}
                      className="absolute inset-0 rounded-xl border border-indigo-400/50 bg-gradient-to-r from-indigo-600/80 to-sky-500/70 shadow-[0_2px_14px_rgba(79,70,229,0.45)]"
                    />
                  )}
                  <Icon className="relative z-10 h-3.5 w-3.5" />
                  <span className="relative z-10">{label}</span>
                </NavLink>
              );
            })}
          </nav>

          {/* Compact Horizontal Nav for Medium Screens */}
          <nav
            aria-label="Compact navigation"
            className="hidden items-center gap-0.5 overflow-x-auto lg:flex xl:hidden"
          >
            {NAV_ITEMS.map(({ to, label }) => {
              const isActive = location.pathname === to || location.pathname.startsWith(`${to}/`);
              return (
                <NavLink
                  key={to}
                  to={to}
                  className={cn(
                    "whitespace-nowrap rounded-lg px-2.5 py-1.5 text-xs font-semibold transition-colors",
                    isActive ? "bg-navy-900 text-white" : "text-slate-600 hover:bg-slate-100 hover:text-navy-900"
                  )}
                >
                  {label}
                </NavLink>
              );
            })}
          </nav>

          {/* Right Controls */}
          <div className="flex items-center gap-2">
            {/* Project Switcher */}
            {projects.length > 0 && (
              <div className="hidden items-center gap-1.5 rounded-xl border border-slate-200 bg-white px-2.5 py-1.5 md:flex">
                <FolderKanban className="h-3.5 w-3.5 text-academic-600 shrink-0" />
                <select
                  aria-label="Select active research project"
                  value={activeProjectId || ""}
                  onChange={(e) => setActiveProjectId(e.target.value || null)}
                  className="max-w-[160px] bg-transparent text-xs font-semibold text-navy-900 focus:outline-none truncate"
                >
                  {projects.map((p) => (
                    <option key={p.id} value={p.id}>
                      {p.title}
                    </option>
                  ))}
                </select>
              </div>
            )}

            {/* Quick Command Search */}
            <button
              onClick={() => setPaletteOpen(true)}
              className="hidden h-9 items-center gap-2 rounded-xl border border-slate-200 bg-white px-3 text-xs text-slate-500 transition-colors hover:border-slate-300 hover:text-navy-900 sm:flex"
              aria-label="Open quick navigation"
            >
              <Search className="h-3.5 w-3.5" />
              <span className="hidden 2xl:inline">Quick jump</span>
              <kbd className="rounded bg-slate-100 px-1.5 py-0.5 font-mono text-[10px] font-medium text-slate-500">
                ⌘K
              </kbd>
            </button>

            {/* User Profile Menu */}
            <div className="relative">
              <button
                onClick={() => setProfileOpen((v) => !v)}
                className="flex items-center gap-2 rounded-xl border border-slate-200 bg-white py-1 pl-1.5 pr-2.5 text-xs transition-colors hover:bg-slate-50"
                aria-label="User menu"
              >
                <span className="flex h-7 w-7 items-center justify-center rounded-lg bg-navy-900 text-[11px] font-bold text-white">
                  {initials}
                </span>
                <ChevronDown className="h-3.5 w-3.5 text-slate-500" />
              </button>

              <AnimatePresence>
                {profileOpen && (
                  <motion.div
                    initial={{ opacity: 0, y: 6, scale: 0.97 }}
                    animate={{ opacity: 1, y: 0, scale: 1 }}
                    exit={{ opacity: 0, y: 6, scale: 0.97 }}
                    transition={{ duration: 0.16 }}
                    className="absolute right-0 mt-2 w-60 overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-elevated"
                  >
                    <div className="border-b border-slate-100 bg-slate-50/70 px-4 py-3">
                      <p className="truncate text-sm font-bold text-navy-900">{user?.full_name}</p>
                      <p className="truncate text-xs text-slate-500">{user?.email}</p>
                    </div>
                    <div className="p-1.5">
                      <Link
                        to="/settings"
                        className="flex items-center gap-2 rounded-xl px-3 py-2 text-xs font-medium text-slate-700 hover:bg-slate-100"
                      >
                        <Settings className="h-4 w-4 text-slate-500" />
                        Profile & Provider Settings
                      </Link>
                      <button
                        onClick={async () => {
                          await logout();
                          navigate("/login");
                        }}
                        className="flex w-full items-center gap-2 rounded-xl px-3 py-2 text-xs font-medium text-rose-600 hover:bg-rose-50"
                      >
                        <LogOut className="h-4 w-4" />
                        Sign out
                      </button>
                    </div>
                  </motion.div>
                )}
              </AnimatePresence>
            </div>

            {/* Mobile Nav Toggle */}
            <button
              onClick={() => setMobileOpen((v) => !v)}
              className="inline-flex h-9 w-9 items-center justify-center rounded-xl border border-slate-200 bg-white text-slate-700 lg:hidden"
              aria-label="Toggle navigation menu"
            >
              {mobileOpen ? <X className="h-4 w-4" /> : <Menu className="h-4 w-4" />}
            </button>
          </div>
        </div>

        {/* Mobile Horizontal Slide Drawer */}
        <AnimatePresence>
          {mobileOpen && (
            <motion.div
              initial={{ height: 0, opacity: 0 }}
              animate={{ height: "auto", opacity: 1 }}
              exit={{ height: 0, opacity: 0 }}
              transition={{ duration: 0.22 }}
              className="overflow-hidden border-t border-slate-200 bg-white lg:hidden"
            >
              <div className="grid grid-cols-2 gap-1.5 p-3 sm:grid-cols-4">
                {NAV_ITEMS.map(({ to, label, icon: Icon }) => {
                  const isActive = location.pathname === to;
                  return (
                    <NavLink
                      key={to}
                      to={to}
                      className={cn(
                        "flex items-center gap-2 rounded-xl px-3 py-2.5 text-xs font-semibold",
                        isActive ? "bg-navy-900 text-white" : "bg-slate-50 text-slate-700 hover:bg-slate-100"
                      )}
                    >
                      <Icon className="h-4 w-4" />
                      {label}
                    </NavLink>
                  );
                })}
              </div>
              {projects.length > 0 && (
                <div className="border-t border-slate-100 px-3 pb-3 pt-2">
                  <select
                    value={activeProjectId || ""}
                    onChange={(e) => setActiveProjectId(e.target.value || null)}
                    className="w-full rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 text-xs font-semibold text-navy-900"
                  >
                    {projects.map((p) => (
                      <option key={p.id} value={p.id}>
                        Active Project: {p.title}
                      </option>
                    ))}
                  </select>
                </div>
              )}
            </motion.div>
          )}
        </AnimatePresence>
      </header>

      {/* Subtle Active Project Context Ribbon */}
      {activeProject && (
        <div className="border-b border-slate-200/70 bg-white/70">
          <div className="mx-auto flex max-w-[1480px] flex-wrap items-center justify-between gap-2 px-4 py-1.5 text-xs text-slate-600 sm:px-6">
            <div className="flex items-center gap-2">
              <span className="h-2 w-2 rounded-full bg-emerald-500" />
              <span className="font-semibold text-navy-900">{activeProject.title}</span>
              {activeProject.domain && (
                <span className="rounded-md bg-slate-100 px-1.5 py-0.5 text-[10px] font-medium text-slate-600">
                  {activeProject.domain}
                </span>
              )}
            </div>
            <div className="flex items-center gap-4 font-mono text-[11px] text-slate-500">
              <span>{activeProject.paper_count} papers</span>
              <span>{activeProject.gap_count} gap suggestions</span>
              <span>{activeProject.run_count} agent runs</span>
            </div>
          </div>
        </div>
      )}

      {/* Main Content */}
      <main className="mx-auto max-w-[1480px] px-4 py-7 sm:px-6">{children}</main>

      {/* Command Palette Modal */}
      <AnimatePresence>
        {paletteOpen && (
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            className="fixed inset-0 z-50 flex items-start justify-center bg-navy-950/35 px-4 pt-24 backdrop-blur-[2px]"
            onClick={() => setPaletteOpen(false)}
          >
            <motion.div
              initial={{ opacity: 0, scale: 0.96, y: -8 }}
              animate={{ opacity: 1, scale: 1, y: 0 }}
              exit={{ opacity: 0, scale: 0.96, y: -8 }}
              onClick={(e) => e.stopPropagation()}
              className="w-full max-w-lg overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-elevated"
            >
              <div className="flex items-center gap-3 border-b border-slate-100 px-4 py-3">
                <Search className="h-4 w-4 text-slate-400" />
                <input
                  autoFocus
                  value={paletteQuery}
                  onChange={(e) => setPaletteQuery(e.target.value)}
                  placeholder="Jump to workspace, library, comparison, gaps..."
                  className="w-full text-sm text-navy-900 placeholder:text-slate-400 focus:outline-none"
                />
                <button
                  onClick={() => setPaletteOpen(false)}
                  className="rounded-md bg-slate-100 px-2 py-0.5 text-[10px] font-semibold text-slate-500"
                >
                  ESC
                </button>
              </div>
              <div className="max-h-72 overflow-y-auto p-2">
                {filteredRoutes.map(({ to, label, icon: Icon }) => (
                  <button
                    key={to}
                    onClick={() => {
                      navigate(to);
                      setPaletteOpen(false);
                      setPaletteQuery("");
                    }}
                    className="flex w-full items-center gap-3 rounded-xl px-3 py-2.5 text-left text-sm font-medium text-slate-700 hover:bg-slate-100 hover:text-navy-900"
                  >
                    <Icon className="h-4 w-4 text-academic-600" />
                    {label}
                  </button>
                ))}
              </div>
            </motion.div>
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  );
}
