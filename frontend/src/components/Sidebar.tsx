import React from 'react';
import { NavLink } from 'react-router-dom';
import {
  LayoutDashboard,
  Users,
  TrendingDown,
  BrainCircuit,
  AlertTriangle,
  Megaphone,
  UserCheck,
  Activity,
  ShieldCheck,
  Calculator,
  Sparkles,
} from 'lucide-react';

const navigation = [
  { name: 'Executive Overview', href: '/overview', icon: LayoutDashboard },
  { name: 'Customer Analytics', href: '/customer-analytics', icon: Users },
  { name: 'Churn Analysis', href: '/churn-analysis', icon: TrendingDown },
  { name: 'ML Predictions', href: '/ml-predictions', icon: BrainCircuit },
  { name: 'High-Risk Customers', href: '/high-risk-customers', icon: AlertTriangle },
  { name: 'Next Best Action', href: '/next-best-action', icon: Sparkles },
  { name: 'Retention Campaigns', href: '/retention-campaigns', icon: Megaphone },
  { name: 'Retention ROI Simulator', href: '/roi-simulator', icon: Calculator },
  { name: 'Customer 360', href: '/customer-360', icon: UserCheck },
  { name: 'Model Performance', href: '/model-performance', icon: Activity },
];

export const Sidebar: React.FC = () => {
  return (
    <aside className="w-64 bg-[#0B1739] text-slate-300 flex flex-col shrink-0 min-h-screen border-r border-slate-800/60">
      {/* Brand */}
      <div className="h-16 flex items-center px-6 border-b border-white/10 gap-3">
        <div className="w-9 h-9 rounded-lg bg-gradient-to-tr from-blue-600 to-teal-500 flex items-center justify-center text-white shadow-md">
          <ShieldCheck className="w-5 h-5" />
        </div>
        <div>
          <span className="font-bold text-white tracking-tight text-base block">ChurnIQ</span>
          <span className="text-[10px] text-teal-300 uppercase tracking-widest font-medium">
            Retention Intelligence
          </span>
        </div>
      </div>

      {/* Nav */}
      <nav className="flex-1 px-3 py-5 space-y-1 overflow-y-auto">
        <div className="px-3 pb-2 text-[10px] font-semibold text-slate-400 uppercase tracking-wider">
          Intelligence Modules
        </div>
        {navigation.map((item) => {
          const Icon = item.icon;
          return (
            <NavLink
              key={item.name}
              to={item.href}
              className={({ isActive }) =>
                `flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium transition-all ${
                  isActive
                    ? 'bg-blue-600 text-white shadow-sm'
                    : 'text-slate-300 hover:text-white hover:bg-white/10'
                }`
              }
            >
              <Icon className="w-4 h-4 shrink-0" />
              <span>{item.name}</span>
            </NavLink>
          );
        })}
      </nav>

      {/* Footer */}
      <div className="p-4 border-t border-white/10 text-xs text-slate-400 flex items-center justify-between">
        <span>IBM Telco Engine</span>
        <span className="inline-flex items-center px-2 py-0.5 rounded text-[10px] font-semibold bg-teal-500/20 text-teal-300 border border-teal-400/30">
          INR (₹)
        </span>
      </div>
    </aside>
  );
};

export default Sidebar;
