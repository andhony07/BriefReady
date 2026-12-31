import React from 'react';
import { NavLink, useNavigate } from 'react-router-dom';
import {
  LayoutDashboard,
  FilePlus2,
  FileCheck2,
  SearchCheck,
  FileText,
  ListChecks,
  MessageSquareMore,
  Map,
  History,
  BookOpen,
  Settings,
  ArrowLeft,
  X,
  Sun,
  Moon,
} from 'lucide-react';
import { useQuery } from '@tanstack/react-query';
import { fetchHealth } from '../services/api';
import { Logo } from './Logo';
import { useTheme } from '../context/ThemeContext';
import { useBrief } from '../context/BriefContext';

interface SidebarProps {
  mobileOpen: boolean;
  onCloseMobile: () => void;
  backendHealthy: boolean | null;
}

const CORE_LINKS = [
  { to: '/dashboard', label: 'Dashboard', icon: LayoutDashboard },
  { to: '/analyze', label: 'New Analysis', icon: FilePlus2 },
  { to: '/history', label: 'Analysis History', icon: History },
];

const WORKSPACE_LINKS = [
  { to: '/results', label: 'Analysis Results', icon: FileCheck2 },
  { to: '/requirements', label: 'Requirements Explorer', icon: SearchCheck },
  { to: '/brief', label: 'Project Brief Editor', icon: FileText },
  { to: '/deliverables', label: 'Deliverables Checklist', icon: ListChecks },
  { to: '/questions', label: 'Client Questions', icon: MessageSquareMore },
  { to: '/roadmap', label: 'Project Roadmap', icon: Map },
];

const SYSTEM_LINKS = [
  { to: '/how-it-works', label: 'How It Works', icon: BookOpen },
  { to: '/settings', label: 'Settings', icon: Settings },
];

export const Sidebar: React.FC<SidebarProps> = ({
  mobileOpen,
  onCloseMobile,
  backendHealthy,
}) => {
  const navigate = useNavigate();
  const { theme, toggleTheme } = useTheme();
  const { currentAnalysis } = useBrief();
  const healthQuery = useQuery({ queryKey: ['health'], queryFn: fetchHealth });
  const isDemoMode = Boolean(healthQuery.data?.demo_mode);

  const renderLink = (item: { to: string; label: string; icon: React.ComponentType<{ className?: string }> }) => {
    const Icon = item.icon;
    return (
      <NavLink
        key={item.to}
        to={item.to}
        onClick={onCloseMobile}
        className={({ isActive }) =>
          `w-full flex items-center gap-3 rounded-xl px-3 py-2 text-[13px] font-medium transition-all ${
            isActive
              ? 'bg-[#29265F] text-white shadow-sm ring-1 ring-[#6557F5]/50'
              : 'text-slate-300 hover:text-white hover:bg-white/5'
          }`
        }
      >
        {({ isActive }) => (
          <>
            <Icon className={`h-4 w-4 shrink-0 ${isActive ? 'text-[#A78BFA]' : 'text-slate-400'}`} />
            <span className="truncate">{item.label}</span>
          </>
        )}
      </NavLink>
    );
  };

  const sidebarContent = (
    <div className="flex h-full flex-col bg-[#10152B] text-white w-64 shrink-0 border-r border-white/10">
      <div className="flex items-center justify-between px-5 py-4 border-b border-white/10">
        <button
          onClick={() => {
            navigate('/');
            onCloseMobile();
          }}
          className="text-left focus:outline-none focus-visible:ring-2 focus-visible:ring-[#A78BFA] rounded-lg"
          aria-label="Return to BriefReady homepage"
        >
          <Logo variant="light" />
        </button>
        <button
          onClick={onCloseMobile}
          className="lg:hidden p-1.5 rounded-lg text-slate-400 hover:text-white hover:bg-white/10"
          aria-label="Close navigation menu"
        >
          <X className="h-5 w-5" />
        </button>
      </div>

      <div className="px-4 pt-4 pb-2">
        <button
          onClick={() => {
            navigate('/analyze');
            onCloseMobile();
          }}
          className="w-full flex items-center justify-center gap-2 rounded-xl gradient-accent px-4 py-2.5 text-sm font-semibold text-white shadow-glow transition-all hover:opacity-95 active:scale-[0.98]"
        >
          <FilePlus2 className="h-4 w-4" />
          New Analysis
        </button>
      </div>

      <nav className="flex-1 px-3 py-2 space-y-4 overflow-y-auto" aria-label="Main navigation">
        <div className="space-y-0.5">
          <p className="px-3 pb-1 text-[10px] font-bold uppercase tracking-wider text-slate-500">
            Overview
          </p>
          {CORE_LINKS.map(renderLink)}
        </div>

        <div className="space-y-0.5">
          <div className="flex items-center justify-between px-3 pb-1">
            <p className="text-[10px] font-bold uppercase tracking-wider text-slate-500">
              Blueprint Studio
            </p>
            {currentAnalysis && (
              <span className="h-1.5 w-1.5 rounded-full bg-[#48D6AE]" title="Active brief loaded" />
            )}
          </div>
          {WORKSPACE_LINKS.map(renderLink)}
        </div>

        <div className="space-y-0.5">
          <p className="px-3 pb-1 text-[10px] font-bold uppercase tracking-wider text-slate-500">
            Platform
          </p>
          {SYSTEM_LINKS.map(renderLink)}
        </div>
      </nav>

      <div className="p-3.5 border-t border-white/10 space-y-2.5">
        <button
          type="button"
          onClick={toggleTheme}
          data-testid="theme-toggle-sidebar"
          aria-label={`Switch to ${theme === 'dark' ? 'light' : 'dark'} mode`}
          aria-pressed={theme === 'dark'}
          className="w-full flex items-center justify-between rounded-xl bg-white/5 hover:bg-white/10 px-3 py-2 text-xs font-medium text-slate-200 transition-colors"
        >
          <span className="flex items-center gap-2">
            {theme === 'dark' ? (
              <Sun className="h-3.5 w-3.5 text-amber-300" />
            ) : (
              <Moon className="h-3.5 w-3.5 text-[#A78BFA]" />
            )}
            {theme === 'dark' ? 'Light Mode' : 'Dark Mode'}
          </span>
          <span className="text-[10px] uppercase tracking-wider text-slate-400">{theme}</span>
        </button>

        <div className="flex items-center gap-2.5 rounded-xl bg-white/5 px-3 py-2">
          <span
            className={`h-2 w-2 rounded-full shrink-0 ${
              backendHealthy === true
                ? 'bg-[#48D6AE] shadow-[0_0_8px_rgba(72,214,174,0.8)]'
                : backendHealthy === false
                ? 'bg-rose-400'
                : 'bg-amber-300 animate-pulse'
            }`}
          />
          <div className="min-w-0">
            <p className="text-[11px] font-semibold text-white truncate">
              {backendHealthy === true
                ? 'FastAPI v3 Online'
                : backendHealthy === false
                ? 'Backend Offline'
                : 'Checking API...'}
            </p>
            <p className="text-[10px] text-slate-400 truncate">
              {isDemoMode ? 'Public Demo · Session Only' : 'SQLite · Rule-based NLP'}
            </p>
          </div>
        </div>

        <button
          onClick={() => {
            navigate('/');
            onCloseMobile();
          }}
          className="w-full flex items-center gap-2 px-3 py-1.5 text-xs font-medium text-slate-400 hover:text-white rounded-lg hover:bg-white/5 transition-colors"
        >
          <ArrowLeft className="h-3.5 w-3.5" />
          Back to Homepage
        </button>
      </div>
    </div>
  );

  return (
    <>
      <aside className="hidden lg:flex h-screen sticky top-0">{sidebarContent}</aside>
      {mobileOpen && (
        <div className="fixed inset-0 z-50 flex lg:hidden" role="dialog" aria-modal="true">
          <div
            className="fixed inset-0 bg-[#10152B]/65 backdrop-blur-sm"
            onClick={onCloseMobile}
            aria-hidden="true"
          />
          <div className="relative z-10 h-full">{sidebarContent}</div>
        </div>
      )}
    </>
  );
};
