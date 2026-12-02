import { useState } from 'react';
import { NavLink, Link, useLocation, useNavigate } from 'react-router-dom';
import { AnimatePresence, motion } from 'motion/react';
import {
  FilePlus2,
  History,
  Home,
  LayoutDashboard,
  LogOut,
  Trash2,
  X,
} from 'lucide-react';
import { useAuth } from '../context/AuthContext.jsx';
import { extractApiError } from '../services/api.js';
import BrandMark from './BrandMark.jsx';
import ConfirmDialog from './ConfirmDialog.jsx';
import { EDITORIAL_EASE } from './MotionPrimitives.jsx';

const NAV_ITEMS = [
  { to: '/dashboard', label: 'Overview', icon: LayoutDashboard },
  { to: '/investigate', label: 'New investigation', icon: FilePlus2 },
  { to: '/history', label: 'Investigation history', icon: History },
];

export default function Sidebar({ mobileOpen = false, onClose }) {
  const { user, logout, deleteAccount } = useAuth();
  const location = useLocation();
  const navigate = useNavigate();
  const [deleteDialogOpen, setDeleteDialogOpen] = useState(false);
  const [deletingAccount, setDeletingAccount] = useState(false);
  const [deleteError, setDeleteError] = useState('');

  const handleLogout = () => {
    logout();
    navigate('/', { replace: true });
  };

  const handleConfirmDeleteAccount = async () => {
    setDeleteError('');
    setDeletingAccount(true);
    try {
      await deleteAccount();
      setDeleteDialogOpen(false);
      onClose?.();
      navigate('/', { replace: true });
    } catch (err) {
      setDeleteError(extractApiError(err, 'Unable to delete your account right now.'));
      setDeleteDialogOpen(false);
    } finally {
      setDeletingAccount(false);
    }
  };

  const navContent = (
    <div className="h-full flex flex-col justify-between bg-[#FFFEFA] border-r border-[#DEDCD3] dark:bg-[var(--rc-surface)] dark:border-[var(--rc-border)] w-64 px-4 py-5">
      <div>
        <div className="flex items-center justify-between px-2 pb-5 mb-5 border-b border-[#DEDCD3] dark:border-[var(--rc-border)]">
          <BrandMark to="/" onClick={onClose} />
          {onClose ? (
            <button
              type="button"
              onClick={onClose}
              aria-label="Close navigation menu"
              className="lg:hidden p-1.5 rounded-md text-[#777970] hover:text-[#202522] hover:bg-[#F5F2EA] dark:text-[var(--rc-ink-secondary)] dark:hover:text-[var(--rc-ink)] dark:hover:bg-[var(--rc-elevated)] cursor-pointer"
            >
              <X className="w-4 h-4" />
            </button>
          ) : null}
        </div>

        <p className="px-2.5 mb-2 text-[11px] font-mono text-[#777970] dark:text-[var(--rc-ink-secondary)] tracking-[0.04em]">
          Investigation desk
        </p>

        <nav aria-label="Workspace navigation" className="space-y-1">
          {NAV_ITEMS.map((item) => {
            const Icon = item.icon;
            const active =
              location.pathname === item.to ||
              (item.to === '/history' && location.pathname.startsWith('/investigations/'));
            return (
              <NavLink
                key={item.to}
                to={item.to}
                onClick={onClose}
                className={`relative flex items-center gap-2.5 px-3 py-2.5 rounded-md text-[13px] font-medium transition-colors whitespace-nowrap ${
                  active
                    ? 'text-[#202522] dark:text-[var(--rc-ink)]'
                    : 'text-[#777970] hover:text-[#202522] hover:bg-[#F5F2EA]/70 dark:text-[var(--rc-ink-secondary)] dark:hover:text-[var(--rc-ink)] dark:hover:bg-[var(--rc-elevated)]'
                }`}
              >
                {active ? (
                  <motion.span
                    layoutId="sidebar-active-indicator"
                    transition={{ duration: 0.2, ease: EDITORIAL_EASE }}
                    className="absolute inset-0 rounded-md bg-[#F5F2EA] border border-[#DEDCD3] dark:bg-[var(--rc-elevated)] dark:border-[var(--rc-border-strong)] dark:shadow-[0_1px_0_rgba(255,255,255,0.03)_inset]"
                    aria-hidden="true"
                  />
                ) : null}
                <Icon
                  className={`relative z-10 w-4 h-4 shrink-0 ${
                    active ? 'text-[#245B49] dark:text-[var(--rc-accent)]' : 'text-[#777970] dark:text-[var(--rc-ink-secondary)]'
                  }`}
                  aria-hidden="true"
                />
                <span className="relative z-10">{item.label}</span>
              </NavLink>
            );
          })}
        </nav>

        <div className="mt-5 pt-4 border-t border-[#DEDCD3] dark:border-[var(--rc-border)]">
          <Link
            to="/"
            onClick={onClose}
            className="flex items-center gap-2.5 px-3 py-2 rounded-md text-[13px] font-medium text-[#777970] hover:text-[#202522] hover:bg-[#F5F2EA]/70 dark:text-[var(--rc-ink-secondary)] dark:hover:text-[var(--rc-ink)] dark:hover:bg-[var(--rc-elevated)] transition-colors whitespace-nowrap"
          >
            <Home className="w-4 h-4 shrink-0" aria-hidden="true" />
            <span>Publication home</span>
          </Link>
        </div>
      </div>

      <div className="pt-4 border-t border-[#DEDCD3] dark:border-[var(--rc-border)] space-y-3">
        <div className="px-2">
          <p className="text-[13px] font-semibold text-[#202522] dark:text-[var(--rc-ink)] truncate">
            {user?.name}
          </p>
          <p className="text-[11px] text-[#777970] dark:text-[var(--rc-ink-secondary)] truncate font-mono mt-0.5">
            {user?.email}
          </p>
        </div>
        <motion.button
          type="button"
          whileTap={{ scale: 0.985 }}
          onClick={handleLogout}
          className="w-full flex items-center justify-center gap-2 px-3 py-2 text-[12px] font-medium rounded-md border border-[#DEDCD3] bg-[#F5F2EA] hover:bg-[#EFECE3] text-[#202522] dark:border-[var(--rc-border)] dark:bg-[var(--rc-elevated)] dark:hover:bg-[var(--rc-elevated-hover)] dark:hover:border-[var(--rc-border-strong)] dark:text-[var(--rc-ink)] transition-colors cursor-pointer"
        >
          <LogOut className="w-3.5 h-3.5 text-[#777970] dark:text-[var(--rc-ink-secondary)]" aria-hidden="true" />
          <span>Logout</span>
        </motion.button>
        {deleteError ? (
          <p role="alert" className="px-1 text-[11px] text-[#8F352E] dark:text-[var(--rc-contradict-ink)] leading-snug">
            {deleteError}
          </p>
        ) : null}
        <button
          type="button"
          onClick={() => {
            setDeleteError('');
            setDeleteDialogOpen(true);
          }}
          className="w-full flex items-center justify-center gap-1.5 px-3 py-1.5 text-[11.5px] font-medium text-[#777970] hover:text-[#8F352E] dark:text-[var(--rc-ink-secondary)] dark:hover:text-[var(--rc-contradict-ink)] transition-colors cursor-pointer"
        >
          <Trash2 className="w-3 h-3" aria-hidden="true" />
          <span>Delete account</span>
        </button>
      </div>
    </div>
  );

  return (
    <>
      <aside className="hidden lg:block shrink-0 sticky top-0 h-screen">{navContent}</aside>

      <AnimatePresence>
        {mobileOpen ? (
          <div className="fixed inset-0 z-40 lg:hidden flex">
            <motion.div
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              exit={{ opacity: 0 }}
              transition={{ duration: 0.18 }}
              className="fixed inset-0 bg-[#202522]/35 dark:bg-[var(--rc-backdrop)] backdrop-blur-[2px]"
              onClick={onClose}
              aria-hidden="true"
            />
            <motion.div
              initial={{ x: -24, opacity: 0.9 }}
              animate={{ x: 0, opacity: 1 }}
              exit={{ x: -24, opacity: 0 }}
              transition={{ duration: 0.2, ease: EDITORIAL_EASE }}
              className="relative z-50 h-full"
            >
              {navContent}
            </motion.div>
          </div>
        ) : null}
      </AnimatePresence>

      <ConfirmDialog
        open={deleteDialogOpen}
        title="Delete account permanently?"
        description="This permanently deletes your RealityCheck account along with every saved investigation and evidence record. This action cannot be undone."
        confirmLabel="Delete account"
        loading={deletingAccount}
        onConfirm={handleConfirmDeleteAccount}
        onCancel={() => {
          if (!deletingAccount) {
            setDeleteDialogOpen(false);
          }
        }}
      />
    </>
  );
}
