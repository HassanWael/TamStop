"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";

import { AuthGuard } from "@/components/auth-guard";
import { SiteHeader } from "@/components/site-header";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { api } from "@/lib/api";
import { isAdmin } from "@/lib/auth";
import { formatMoney, methodLabel, STATUS_META } from "@/lib/payments";
import type { AdminStats, Currency, Payment } from "@/lib/types";

function StatCard({
  label,
  value,
  sub,
}: {
  label: string;
  value: React.ReactNode;
  sub?: React.ReactNode;
}) {
  return (
    <Card>
      <CardContent className="py-4">
        <div className="text-xs font-semibold uppercase tracking-wide text-muted-foreground">
          {label}
        </div>
        <div className="text-3xl font-extrabold">{value}</div>
        {sub && <div className="text-xs text-muted-foreground">{sub}</div>}
      </CardContent>
    </Card>
  );
}

function BarRow({
  label,
  value,
  max,
  className,
}: {
  label: React.ReactNode;
  value: number;
  max: number;
  className?: string;
}) {
  const pct = max > 0 ? Math.max(4, Math.round((value / max) * 100)) : 0;
  return (
    <div className="flex items-center gap-3">
      <div className="w-32 shrink-0 text-sm">{label}</div>
      <div className="h-3 flex-1 overflow-hidden rounded-full bg-muted">
        <div className={`h-full rounded-full ${className ?? "bg-primary"}`} style={{ width: `${pct}%` }} />
      </div>
      <div className="w-8 shrink-0 text-right text-sm font-semibold">{value}</div>
    </div>
  );
}

function Chips({ totals }: { totals: Record<string, number> }) {
  const entries = Object.entries(totals);
  if (entries.length === 0) return <span className="text-sm text-muted-foreground">—</span>;
  return (
    <div className="flex flex-wrap gap-2">
      {entries.map(([currency, amount]) => (
        <span
          key={currency}
          className="rounded-brand bg-highlight px-3 py-1 font-extrabold text-highlight-foreground"
        >
          {formatMoney(amount, currency as Currency)}
        </span>
      ))}
    </div>
  );
}

function Dashboard() {
  const router = useRouter();
  const [stats, setStats] = useState<AdminStats | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [allowed, setAllowed] = useState<boolean | null>(null);

  useEffect(() => {
    if (!isAdmin()) {
      setAllowed(false);
      router.replace("/products");
      return;
    }
    setAllowed(true);
    api
      .getAdminStats()
      .then(setStats)
      .catch(() => setError("Failed to load dashboard."));
  }, [router]);

  if (allowed === false) return null;
  if (error) return <p className="text-destructive">{error}</p>;
  if (!stats) return <Skeleton className="h-96 w-full max-w-4xl" />;

  const statusMax = Math.max(1, ...Object.values(stats.by_status));
  const methodMax = Math.max(1, ...Object.values(stats.by_method));

  return (
    <div className="max-w-4xl space-y-6">
      <h1 className="text-2xl font-extrabold">Admin dashboard 📊</h1>

      <div className="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-5">
        <StatCard
          label="Users"
          value={stats.users.total}
          sub={`${stats.users.admins} admin · ${stats.users.regular} user`}
        />
        <StatCard label="Products" value={stats.products} />
        <StatCard label="Orders" value={stats.orders} />
        <StatCard label="Payments" value={stats.payments_total} />
        <StatCard
          label="Success rate"
          value={`${Math.round(stats.success_rate * 100)}%`}
          sub="captured / decided"
        />
      </div>

      <div className="grid gap-4 md:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle className="text-base">Revenue (captured)</CardTitle>
          </CardHeader>
          <CardContent>
            <Chips totals={stats.captured_total} />
          </CardContent>
        </Card>
        <Card>
          <CardHeader>
            <CardTitle className="text-base">Refunded</CardTitle>
          </CardHeader>
          <CardContent>
            <Chips totals={stats.refunded_total} />
          </CardContent>
        </Card>
      </div>

      <div className="grid gap-4 md:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle className="text-base">Payments by status</CardTitle>
          </CardHeader>
          <CardContent className="space-y-2">
            {Object.entries(stats.by_status).map(([status, n]) => (
              <BarRow
                key={status}
                label={
                  <span
                    className={`rounded-full px-2 py-0.5 text-xs font-bold ${
                      STATUS_META[status as Payment["status"]]?.className ?? ""
                    }`}
                  >
                    {STATUS_META[status as Payment["status"]]?.label ?? status}
                  </span>
                }
                value={n}
                max={statusMax}
              />
            ))}
          </CardContent>
        </Card>
        <Card>
          <CardHeader>
            <CardTitle className="text-base">Payments by method</CardTitle>
          </CardHeader>
          <CardContent className="space-y-2">
            {Object.entries(stats.by_method).map(([method, n]) => (
              <BarRow
                key={method}
                label={methodLabel(method as Payment["method"])}
                value={n}
                max={methodMax}
                className="bg-secondary-foreground"
              />
            ))}
          </CardContent>
        </Card>
      </div>

      <Card>
        <CardHeader>
          <CardTitle className="text-base">Recent payments</CardTitle>
        </CardHeader>
        <CardContent className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b text-left text-muted-foreground">
                <th className="py-2 pr-3 font-semibold">#</th>
                <th className="py-2 pr-3 font-semibold">User</th>
                <th className="py-2 pr-3 font-semibold">Method</th>
                <th className="py-2 pr-3 font-semibold">Amount</th>
                <th className="py-2 pr-3 font-semibold">Status</th>
                <th className="py-2 font-semibold">When</th>
              </tr>
            </thead>
            <tbody>
              {stats.recent_payments.map((p) => (
                <tr key={p.payment_id} className="border-b last:border-0">
                  <td className="py-2 pr-3">{p.payment_id}</td>
                  <td className="py-2 pr-3">{p.username}</td>
                  <td className="py-2 pr-3">{methodLabel(p.method)}</td>
                  <td className="py-2 pr-3 font-semibold">
                    {formatMoney(p.amount, p.currency)}
                  </td>
                  <td className="py-2 pr-3">
                    <span
                      className={`rounded-full px-2 py-0.5 text-xs font-bold ${STATUS_META[p.status].className}`}
                    >
                      {STATUS_META[p.status].label}
                    </span>
                  </td>
                  <td className="py-2 text-muted-foreground">
                    {new Date(p.created_at).toLocaleString()}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </CardContent>
      </Card>
    </div>
  );
}

export default function AdminPage() {
  return (
    <AuthGuard>
      <SiteHeader />
      <main className="container py-8">
        <Dashboard />
      </main>
    </AuthGuard>
  );
}
