import React, { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { CheckCircle2, KeyRound, Server, User } from "lucide-react";
import { Badge, Button, Card, PageTransition } from "@/components/ui/primitives";
import { useAuth } from "@/context/AuthContext";
import { api, getApiErrorMessage } from "@/lib/api";
import type { UsageSummary } from "@/types/api";

export function SettingsPage() {
  const { user, refreshUser } = useAuth();
  const [fullName, setFullName] = useState(user?.full_name || "");
  const [institution, setInstitution] = useState(user?.institution || "");
  const [profileMsg, setProfileMsg] = useState<string | null>(null);
  const [currentPassword, setCurrentPassword] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [pwdMsg, setPwdMsg] = useState<string | null>(null);
  const [pwdErr, setPwdErr] = useState<string | null>(null);

  const { data: sys } = useQuery({
    queryKey: ["system-status"],
    queryFn: async () => (await api.get("/system/status")).data,
  });

  const { data: usage } = useQuery({
    queryKey: ["system-usage"],
    queryFn: async () => (await api.get<UsageSummary>("/system/usage")).data,
  });

  const saveProfile = async (e: React.FormEvent) => {
    e.preventDefault();
    await api.patch("/auth/me", { full_name: fullName, institution });
    await refreshUser();
    setProfileMsg("Profile updated.");
  };

  const changePwd = async (e: React.FormEvent) => {
    e.preventDefault();
    setPwdErr(null);
    setPwdMsg(null);
    try {
      const { data } = await api.post("/auth/change-password", {
        current_password: currentPassword,
        new_password: newPassword,
      });
      setPwdMsg(data.message);
      setCurrentPassword("");
      setNewPassword("");
    } catch (err) {
      setPwdErr(getApiErrorMessage(err));
    }
  };

  return (
    <PageTransition className="space-y-6">
      <div>
        <h1 className="text-2xl font-extrabold tracking-tight text-navy-900">Settings &amp; Provider Status</h1>
        <p className="mt-1 text-sm text-slate-500">
          Manage your profile, security credentials, and inspect backend LLM/source configuration.
        </p>
      </div>

      <div className="grid gap-6 lg:grid-cols-2">
        <Card className="p-6 space-y-4">
          <div className="flex items-center gap-2">
            <User className="h-4 w-4 text-academic-600" />
            <h2 className="text-base font-bold text-navy-900">Researcher Profile</h2>
          </div>
          {profileMsg && <p className="text-xs text-emerald-700">{profileMsg}</p>}
          <form onSubmit={saveProfile} className="space-y-3">
            <div>
              <label className="mb-1 block text-xs font-semibold">Full name</label>
              <input value={fullName} onChange={(e) => setFullName(e.target.value)} className="w-full rounded-xl border border-slate-200 px-3 py-2 text-sm" />
            </div>
            <div>
              <label className="mb-1 block text-xs font-semibold">Institution</label>
              <input value={institution} onChange={(e) => setInstitution(e.target.value)} className="w-full rounded-xl border border-slate-200 px-3 py-2 text-sm" />
            </div>
            <div>
              <label className="mb-1 block text-xs font-semibold">Email</label>
              <input disabled value={user?.email || ""} className="w-full rounded-xl border border-slate-100 bg-slate-50 px-3 py-2 text-sm text-slate-500" />
            </div>
            <Button type="submit" size="sm">Save Profile</Button>
          </form>
        </Card>

        <Card className="p-6 space-y-4">
          <div className="flex items-center gap-2">
            <Server className="h-4 w-4 text-academic-600" />
            <h2 className="text-base font-bold text-navy-900">Backend System Status</h2>
          </div>
          {sys && (
            <div className="space-y-3 text-xs">
              <div className="flex items-center justify-between rounded-xl bg-slate-50 px-3.5 py-2.5">
                <span className="font-semibold text-slate-700">LLM Synthesis Provider</span>
                <Badge variant={sys.llm_configured ? "emerald" : "amber"}>
                  {sys.llm_configured ? `Active: ${sys.active_llm_provider}` : "Not Configured"}
                </Badge>
              </div>
              <div className="flex items-center justify-between rounded-xl bg-slate-50 px-3.5 py-2.5">
                <span className="font-semibold text-slate-700">Database Dialect</span>
                <Badge variant="navy" className="uppercase">{sys.database_dialect}</Badge>
              </div>
              <div className="flex items-center justify-between rounded-xl bg-slate-50 px-3.5 py-2.5">
                <span className="font-semibold text-slate-700">Academic Adapters</span>
                <span className="font-mono text-slate-600">{(sys.supported_academic_sources || []).join(", ")}</span>
              </div>
              <div className="flex items-center justify-between rounded-xl bg-slate-50 px-3.5 py-2.5">
                <span className="font-semibold text-slate-700">Max PDF Upload</span>
                <span className="font-mono text-slate-600">{sys.max_upload_mb} MB</span>
              </div>
              <p className="text-[11px] text-slate-500">
                Secrets are never exposed to the browser. Configure <code className="font-mono">GEMINI_API_KEY</code>, <code className="font-mono">GROQ_API_KEY</code>, or <code className="font-mono">OPENROUTER_API_KEY</code> inside your project root <code className="font-mono">.env</code> file, then restart the backend.
              </p>
            </div>
          )}
        </Card>

        <Card className="p-6 space-y-4 lg:col-span-2">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h2 className="text-base font-bold text-navy-900">Credential Presence &amp; Monthly API Usage</h2>
            {usage && (
              <Badge variant="navy">
                Est. Month Spend: ${usage.monthly_estimated_cost_usd.toFixed(4)}
                {usage.monthly_budget_cap_usd > 0 ? ` / $${usage.monthly_budget_cap_usd.toFixed(2)}` : " (tracking)"}
              </Badge>
            )}
          </div>
          {usage && (
            <div className="grid gap-2.5 sm:grid-cols-2 lg:grid-cols-4 text-xs">
              {Object.entries(usage.credentials_configured).map(([k, present]) => (
                <div key={k} className="flex items-center justify-between rounded-xl border border-slate-100 bg-slate-50 px-3 py-2">
                  <span className="font-mono text-[11px] text-slate-700 truncate pr-2">{k}</span>
                  <Badge variant={present ? "emerald" : "slate"}>{present ? "Set" : "Empty"}</Badge>
                </div>
              ))}
            </div>
          )}
          <p className="text-[11px] text-slate-500">
            Boolean presence check only — secret values are never transmitted or rendered in the browser. Edit your local <code className="font-mono">.env</code> file to configure keys.
          </p>
        </Card>

        <Card className="p-6 space-y-4 lg:col-span-2">
          <div className="flex items-center gap-2">
            <KeyRound className="h-4 w-4 text-academic-600" />
            <h2 className="text-base font-bold text-navy-900">Change Password</h2>
          </div>
          {pwdErr && <p className="text-xs text-rose-600">{pwdErr}</p>}
          {pwdMsg && (
            <p className="flex items-center gap-1.5 text-xs text-emerald-700">
              <CheckCircle2 className="h-3.5 w-3.5" /> {pwdMsg}
            </p>
          )}
          <form onSubmit={changePwd} className="grid gap-3 md:grid-cols-3 items-end">
            <div>
              <label className="mb-1 block text-xs font-semibold">Current password</label>
              <input type="password" required value={currentPassword} onChange={(e) => setCurrentPassword(e.target.value)} className="w-full rounded-xl border border-slate-200 px-3 py-2 text-sm" />
            </div>
            <div>
              <label className="mb-1 block text-xs font-semibold">New password</label>
              <input type="password" required minLength={8} value={newPassword} onChange={(e) => setNewPassword(e.target.value)} className="w-full rounded-xl border border-slate-200 px-3 py-2 text-sm" />
            </div>
            <Button type="submit" variant="outline">Update Password</Button>
          </form>
        </Card>
      </div>
    </PageTransition>
  );
}
