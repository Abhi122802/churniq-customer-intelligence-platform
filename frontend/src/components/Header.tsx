import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { LogIn, LogOut, Search, Server, Shield, X } from 'lucide-react';
import { useApiHealth } from '../hooks/useApi';
import { useAuth } from '../hooks/useAuth';

export const Header: React.FC = () => {
  const { health, loading } = useApiHealth();
  const { user, loginModalOpen, setLoginModalOpen, login, logout } = useAuth();
  const [customerQuery, setCustomerQuery] = useState('');
  const [email, setEmail] = useState('admin@churniq.ai');
  const [password, setPassword] = useState('Admin@123');
  const [authError, setAuthError] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const navigate = useNavigate();

  const handleCustomerSearch = (e: React.FormEvent) => {
    e.preventDefault();
    const trimmed = customerQuery.trim();
    if (!trimmed) return;
    navigate(`/customers/${encodeURIComponent(trimmed)}`);
  };

  const handleLoginSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setAuthError('');
    setSubmitting(true);
    try {
      await login(email, password);
    } catch {
      setAuthError('Invalid credentials. Try one of the demo accounts below.');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <>
      <header className="h-16 bg-white border-b border-slate-200 px-6 flex items-center justify-between sticky top-0 z-30 shadow-2xs">
        <form onSubmit={handleCustomerSearch} className="relative w-80">
          <Search className="w-4 h-4 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
          <input
            type="text"
            value={customerQuery}
            onChange={(e) => setCustomerQuery(e.target.value)}
            placeholder="Lookup Customer ID (e.g. 7590-VHVEG)..."
            className="w-full bg-slate-50 border border-slate-200 rounded-lg pl-9 pr-4 py-1.5 text-xs text-slate-800 placeholder-slate-400 focus:outline-none focus:border-blue-500 focus:bg-white transition-colors"
          />
        </form>

        <div className="flex items-center gap-4">
          {/* API Health */}
          <div className="hidden md:flex items-center gap-2 px-3 py-1 bg-slate-50 border border-slate-200 rounded-full text-xs">
            <Server className="w-3.5 h-3.5 text-slate-500" />
            <span className="text-slate-600 font-medium">API:</span>
            {loading ? (
              <span className="text-amber-600 font-medium">Checking...</span>
            ) : health?.status === 'healthy' ? (
              <span className="flex items-center gap-1.5 text-emerald-700 font-semibold">
                <span className="w-2 h-2 rounded-full bg-emerald-500" />
                Live
              </span>
            ) : (
              <span className="text-red-600 font-semibold">Offline</span>
            )}
          </div>

          {user ? (
            <div className="flex items-center gap-3 pl-3 border-l border-slate-200">
              <div className="w-8 h-8 rounded-full bg-blue-600 flex items-center justify-center font-semibold text-xs text-white">
                {user.full_name.slice(0, 2).toUpperCase()}
              </div>
              <div className="hidden sm:block text-left">
                <span className="text-xs font-semibold text-slate-800 block leading-tight">{user.full_name}</span>
                <span className="text-[10px] text-teal-700 font-medium uppercase">{user.role}</span>
              </div>
              <button
                onClick={logout}
                title="Sign out"
                className="p-1.5 text-slate-500 hover:text-red-600 hover:bg-red-50 rounded-lg transition-colors"
              >
                <LogOut className="w-4 h-4" />
              </button>
            </div>
          ) : (
            <button
              onClick={() => setLoginModalOpen(true)}
              className="inline-flex items-center gap-1.5 px-3.5 py-1.5 rounded-lg text-xs font-semibold bg-blue-600 text-white hover:bg-blue-700 transition-colors shadow-sm"
            >
              <LogIn className="w-3.5 h-3.5" />
              Sign In
            </button>
          )}
        </div>
      </header>

      {/* Login Modal */}
      {loginModalOpen && (
        <div className="fixed inset-0 z-50 bg-slate-900/50 backdrop-blur-xs flex items-center justify-center p-4">
          <div className="bg-white rounded-2xl shadow-xl border border-slate-200 max-w-md w-full p-6">
            <div className="flex items-center justify-between mb-4">
              <div className="flex items-center gap-2">
                <Shield className="w-5 h-5 text-blue-600" />
                <h2 className="text-lg font-bold text-slate-900">Sign In to ChurnIQ</h2>
              </div>
              <button
                onClick={() => setLoginModalOpen(false)}
                className="p-1 text-slate-400 hover:text-slate-700 rounded-lg"
              >
                <X className="w-5 h-5" />
              </button>
            </div>

            <form onSubmit={handleLoginSubmit} className="space-y-4">
              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">Email</label>
                <input
                  type="email"
                  required
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  className="w-full px-3 py-2 border border-slate-300 rounded-lg text-sm focus:outline-none focus:border-blue-500"
                />
              </div>
              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">Password</label>
                <input
                  type="password"
                  required
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  className="w-full px-3 py-2 border border-slate-300 rounded-lg text-sm focus:outline-none focus:border-blue-500"
                />
              </div>
              {authError && <p className="text-xs text-red-600 font-medium">{authError}</p>}

              <button
                type="submit"
                disabled={submitting}
                className="w-full py-2.5 rounded-lg bg-blue-600 text-white text-sm font-semibold hover:bg-blue-700 disabled:opacity-60"
              >
                {submitting ? 'Signing in...' : 'Sign In'}
              </button>
            </form>

            <div className="mt-4 pt-4 border-t border-slate-200">
              <p className="text-[11px] font-semibold text-slate-500 uppercase mb-2">Quick Demo Roles</p>
              <div className="grid grid-cols-3 gap-2 text-xs">
                <button
                  type="button"
                  onClick={() => {
                    setEmail('admin@churniq.ai');
                    setPassword('Admin@123');
                  }}
                  className="px-2 py-1.5 rounded border border-slate-200 hover:bg-blue-50 text-slate-700 font-medium"
                >
                  Admin
                </button>
                <button
                  type="button"
                  onClick={() => {
                    setEmail('analyst@churniq.ai');
                    setPassword('Analyst@123');
                  }}
                  className="px-2 py-1.5 rounded border border-slate-200 hover:bg-blue-50 text-slate-700 font-medium"
                >
                  Analyst
                </button>
                <button
                  type="button"
                  onClick={() => {
                    setEmail('viewer@churniq.ai');
                    setPassword('Viewer@123');
                  }}
                  className="px-2 py-1.5 rounded border border-slate-200 hover:bg-blue-50 text-slate-700 font-medium"
                >
                  Viewer
                </button>
              </div>
            </div>
          </div>
        </div>
      )}
    </>
  );
};

export default Header;
