import React, { useState } from 'react';
import { NavLink, Outlet } from 'react-router-dom';
import {
  History,
  LogOut,
  Menu,
  Search,
  Settings,
  Sparkles,
  Users,
  X,
} from 'lucide-react';
import { useAuth } from '../context/AuthContext';

const NAV_ITEMS = [
  { to: '/', label: 'AI Search', icon: Search },
  { to: '/leads', label: 'Leads', icon: Users },
  { to: '/history', label: 'Search History', icon: History },
  { to: '/settings', label: 'Settings', icon: Settings },
];

export function Layout() {
  const { user, logout } = useAuth();
  const [mobileOpen, setMobileOpen] = useState(false);

  const navLinkClass = ({ isActive }: { isActive: boolean }) =>
    `group flex items-center gap-3 rounded-xl px-3.5 py-3 text-sm font-medium transition-colors ${
      isActive
        ? 'bg-white/10 text-white shadow-sm ring-1 ring-white/10'
        : 'text-slate-300 hover:bg-white/[0.06] hover:text-white'
    }`;
  const initials = (user?.name || user?.email || 'U').charAt(0).toUpperCase();

  return (
    <div className="min-h-screen bg-[#f4f6fb] md:grid md:grid-cols-[252px_minmax(0,1fr)]">
      <aside className="hidden min-h-screen flex-col bg-[#111a31] px-4 py-5 text-white md:sticky md:top-0 md:flex md:h-screen">
        <div className="flex items-center gap-3 px-2 pb-8 pt-1">
          <div className="flex h-10 w-10 items-center justify-center rounded-2xl bg-gradient-to-br from-indigo-500 to-violet-600 text-white shadow-lg shadow-indigo-950/40">
            <Sparkles className="h-5 w-5" />
          </div>
          <div>
            <h1 className="text-sm font-semibold tracking-wide text-white">LeadGen AI</h1>
            <p className="mt-0.5 text-[11px] text-slate-400">Prospecting workspace</p>
          </div>
        </div>

        <p className="px-3 pb-2 text-[10px] font-semibold uppercase tracking-[0.18em] text-slate-500">
          Workspace
        </p>
        <nav className="flex-1 space-y-1.5">
          {NAV_ITEMS.map(({ to, label, icon: Icon }) => (
            <NavLink key={to} to={to} end={to === '/'} className={navLinkClass}>
              <Icon className="h-4 w-4 shrink-0 text-slate-400 group-[.active]:text-indigo-200" />
              {label}
            </NavLink>
          ))}
        </nav>

        <div className="mt-5 rounded-2xl border border-white/10 bg-white/[0.05] p-3">
          <div className="flex items-center gap-3">
            <span className="flex h-9 w-9 shrink-0 items-center justify-center rounded-full bg-indigo-400/20 text-sm font-semibold text-indigo-100">
              {initials}
            </span>
            <div className="min-w-0">
              <p className="truncate text-xs font-semibold text-white">
                {user?.name || 'Your account'}
              </p>
              <p className="truncate text-[11px] text-slate-400">{user?.email}</p>
            </div>
          </div>
          <button
            onClick={() => void logout()}
            className="mt-3 flex w-full items-center gap-2 rounded-xl px-2.5 py-2 text-xs font-medium text-slate-300 hover:bg-rose-500/10 hover:text-rose-200"
          >
            <LogOut className="h-3.5 w-3.5" />
            Sign out
          </button>
        </div>
      </aside>

      <div className="min-w-0">
        <header className="sticky top-0 z-30 flex items-center justify-between border-b border-slate-200/80 bg-white/90 px-4 py-3 backdrop-blur-xl md:hidden">
          <div className="flex items-center gap-2">
            <span className="flex h-8 w-8 items-center justify-center rounded-xl bg-indigo-600 text-white">
              <Sparkles className="h-4 w-4" />
            </span>
            <span className="font-semibold tracking-tight text-slate-900">LeadGen AI</span>
          </div>
          <button
            onClick={() => setMobileOpen(!mobileOpen)}
            aria-label="Toggle navigation"
            aria-expanded={mobileOpen}
            className="rounded-xl p-2 text-slate-600 hover:bg-slate-100"
          >
            {mobileOpen ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
          </button>
        </header>

        {mobileOpen && (
          <div className="absolute inset-x-0 z-20 border-b border-slate-200 bg-[#111a31] p-4 text-white shadow-2xl md:hidden">
            <nav className="space-y-1.5">
              {NAV_ITEMS.map(({ to, label, icon: Icon }) => (
                <NavLink
                  key={to}
                  to={to}
                  end={to === '/'}
                  onClick={() => setMobileOpen(false)}
                  className={navLinkClass}
                >
                  <Icon className="h-4 w-4" />
                  {label}
                </NavLink>
              ))}
            </nav>
            <button
              onClick={() => {
                setMobileOpen(false);
                void logout();
              }}
              className="mt-3 flex w-full items-center gap-2 rounded-xl px-3.5 py-3 text-sm text-rose-200 hover:bg-rose-500/10"
            >
              <LogOut className="h-4 w-4" />
              Sign out
            </button>
          </div>
        )}

        <main className="min-h-screen p-4 sm:p-7 lg:px-10 lg:py-9">
          <div className="mx-auto max-w-[1440px]">
            <Outlet />
          </div>
        </main>
      </div>
    </div>
  );
}
