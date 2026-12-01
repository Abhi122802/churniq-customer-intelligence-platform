export const formatINR = (amount: number | undefined | null, decimals = 2): string => {
  const val = Number(amount ?? 0);
  return new Intl.NumberFormat('en-IN', {
    style: 'currency',
    currency: 'INR',
    minimumFractionDigits: decimals,
    maximumFractionDigits: decimals,
  }).format(val);
};

export const formatCompactINR = (amount: number | undefined | null): string => {
  const val = Number(amount ?? 0);
  if (val >= 1_00_00_000) return `₹${(val / 1_00_00_000).toFixed(2)} Cr`;
  if (val >= 1_00_000) return `₹${(val / 1_00_000).toFixed(2)} L`;
  if (val >= 1_000) return `₹${(val / 1_000).toFixed(1)}K`;
  return formatINR(val, 0);
};

export const formatPercent = (value: number | undefined | null, isFraction = false): string => {
  const num = Number(value ?? 0);
  const pct = isFraction ? num * 100 : num;
  return `${pct.toFixed(1)}%`;
};

export const formatNumber = (value: number | undefined | null): string => {
  return new Intl.NumberFormat('en-IN').format(Number(value ?? 0));
};

export const getRiskBadgeClasses = (risk: string): string => {
  switch (risk) {
    case 'High':
      return 'bg-red-50 text-red-700 border border-red-200';
    case 'Medium':
      return 'bg-amber-50 text-amber-700 border border-amber-200';
    default:
      return 'bg-emerald-50 text-emerald-700 border border-emerald-200';
  }
};
