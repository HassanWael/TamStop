"use client";

import { useEffect, useState } from "react";
import Link from "next/link";

import { AuthGuard } from "@/components/auth-guard";
import { SiteHeader } from "@/components/site-header";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { api } from "@/lib/api";
import { formatMoney, methodLabel, STATUS_META } from "@/lib/payments";
import type { Payment, PaymentEvent, Profile } from "@/lib/types";

function StatusBadge({ status }: { status: Payment["status"] }) {
  const meta = STATUS_META[status];
  return (
    <span className={`rounded-full px-2 py-0.5 text-xs font-bold ${meta.className}`}>
      {meta.label}
    </span>
  );
}

function StatCard({ label, value }: { label: string; value: React.ReactNode }) {
  return (
    <Card className="text-center">
      <CardContent className="py-4">
        <div className="text-2xl font-extrabold">{value}</div>
        <div className="text-xs font-semibold uppercase tracking-wide text-muted-foreground">
          {label}
        </div>
      </CardContent>
    </Card>
  );
}

function EventTimeline({ paymentId }: { paymentId: number }) {
  const [events, setEvents] = useState<PaymentEvent[] | null>(null);

  useEffect(() => {
    let active = true;
    api
      .getPaymentEvents(paymentId)
      .then((e) => active && setEvents(e))
      .catch(() => active && setEvents([]));
    return () => {
      active = false;
    };
  }, [paymentId]);

  if (!events) return <Skeleton className="h-16 w-full" />;
  if (events.length === 0)
    return <p className="text-sm text-muted-foreground">No events recorded.</p>;

  return (
    <ol className="space-y-2 border-l-2 border-border pl-4">
      {events.map((e, i) => (
        <li key={i} className="relative">
          <span className="absolute -left-[21px] top-1.5 h-2.5 w-2.5 rounded-full bg-primary" />
          <div className="flex flex-wrap items-baseline justify-between gap-x-3">
            <span className="font-semibold">{e.event_type}</span>
            <span className="text-xs text-muted-foreground">
              {new Date(e.created_at).toLocaleString()}
            </span>
          </div>
          <div className="text-xs text-muted-foreground">
            {e.from_status ? `${e.from_status} → ` : ""}
            {e.to_status}
            {e.detail ? ` · ${e.detail}` : ""}
          </div>
        </li>
      ))}
    </ol>
  );
}

function PaymentRow({ payment }: { payment: Payment }) {
  const [open, setOpen] = useState(false);
  return (
    <div className="rounded-brand border border-border p-3">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-3">
          <StatusBadge status={payment.status} />
          <div>
            <div className="font-semibold">{methodLabel(payment.method)}</div>
            <div className="text-xs text-muted-foreground">
              #{payment.payment_id} · {new Date(payment.created_at).toLocaleString()}
            </div>
          </div>
        </div>
        <div className="flex items-center gap-3">
          <span className="font-extrabold">
            {formatMoney(payment.amount, payment.currency)}
          </span>
          <Button variant="outline" size="sm" onClick={() => setOpen((v) => !v)}>
            {open ? "Hide log" : "View log"}
          </Button>
        </div>
      </div>
      {payment.failure_reason && (
        <p className="mt-2 text-xs font-semibold text-destructive">
          Reason: {payment.failure_reason}
        </p>
      )}
      {open && (
        <div className="mt-3 border-t pt-3">
          <EventTimeline paymentId={payment.payment_id} />
        </div>
      )}
    </div>
  );
}

function ProfileView() {
  const [profile, setProfile] = useState<Profile | null>(null);
  const [payments, setPayments] = useState<Payment[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    Promise.all([api.getProfile(), api.listPayments(1, 50)])
      .then(([p, history]) => {
        if (!active) return;
        setProfile(p);
        setPayments(history.items);
      })
      .catch(() => active && setError("Failed to load your profile."))
      .finally(() => active && setLoading(false));
    return () => {
      active = false;
    };
  }, []);

  if (loading) return <Skeleton className="h-96 w-full max-w-3xl" />;
  if (error || !profile) return <p className="text-destructive">{error}</p>;

  const { stats } = profile;
  const capturedTotals = Object.entries(stats.captured_total);

  return (
    <div className="max-w-3xl space-y-6">
      <Card className="animate-pop-in shadow-brand">
        <CardHeader className="flex flex-row items-center gap-4 space-y-0">
          <span className="flex h-14 w-14 items-center justify-center rounded-full bg-primary text-2xl font-extrabold text-primary-foreground">
            {profile.username.charAt(0).toUpperCase()}
          </span>
          <div>
            <CardTitle className="text-2xl font-extrabold">{profile.username}</CardTitle>
            <p className="text-sm text-muted-foreground">
              Member since {new Date(profile.created_at).toLocaleDateString()}
            </p>
          </div>
        </CardHeader>
      </Card>

      <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
        <StatCard label="Payments" value={stats.total_payments} />
        <StatCard label="Captured" value={stats.by_status.captured ?? 0} />
        <StatCard label="Failed" value={stats.by_status.failed ?? 0} />
        <StatCard label="Refunded" value={stats.by_status.refunded ?? 0} />
      </div>

      {capturedTotals.length > 0 && (
        <Card>
          <CardHeader>
            <CardTitle className="text-base">Total captured</CardTitle>
          </CardHeader>
          <CardContent className="flex flex-wrap gap-2">
            {capturedTotals.map(([currency, amount]) => (
              <span
                key={currency}
                className="rounded-brand bg-highlight px-3 py-1 font-extrabold text-highlight-foreground"
              >
                {formatMoney(amount, currency as Payment["currency"])}
              </span>
            ))}
          </CardContent>
        </Card>
      )}

      <div className="space-y-3">
        <h2 className="text-lg font-extrabold">Payment history</h2>
        {payments.length === 0 ? (
          <div className="space-y-3 rounded-brand border border-dashed border-border p-6 text-center">
            <p className="text-muted-foreground">No payments yet.</p>
            <Button asChild>
              <Link href="/products">Browse products</Link>
            </Button>
          </div>
        ) : (
          payments.map((p) => <PaymentRow key={p.payment_id} payment={p} />)
        )}
      </div>
    </div>
  );
}

export default function ProfilePage() {
  return (
    <AuthGuard>
      <SiteHeader />
      <main className="container py-8">
        <ProfileView />
      </main>
    </AuthGuard>
  );
}
