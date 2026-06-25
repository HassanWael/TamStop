"use client";

import { useEffect, useState, type ReactNode } from "react";
import Link from "next/link";

import { AuthGuard } from "@/components/auth-guard";
import { SiteHeader } from "@/components/site-header";
import { Button } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardDescription,
  CardFooter,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { api, ApiError } from "@/lib/api";
import { locationLabel } from "@/lib/locations";
import { formatMoney, methodLabel, STATUS_META } from "@/lib/payments";
import type { Payment, Product } from "@/lib/types";

interface Receipt {
  payment: Payment;
  product: Product;
}

function Row({ label, value }: { label: string; value: ReactNode }) {
  return (
    <div className="flex items-center justify-between gap-4 border-b pb-2 last:border-0 last:pb-0">
      <span className="text-sm text-muted-foreground">{label}</span>
      <span className="text-right font-medium">{value}</span>
    </div>
  );
}

function ReceiptView() {
  const [receipt, setReceipt] = useState<Receipt | null>(null);
  const [ready, setReady] = useState(false);
  const [refunding, setRefunding] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const raw = sessionStorage.getItem("last_payment");
    if (raw) {
      try {
        setReceipt(JSON.parse(raw) as Receipt);
      } catch {
        setReceipt(null);
      }
    }
    setReady(true);
  }, []);

  async function handleRefund() {
    if (!receipt) return;
    setRefunding(true);
    setError(null);
    try {
      const updated = await api.refundPayment(receipt.payment.payment_id);
      const next = { ...receipt, payment: updated };
      setReceipt(next);
      sessionStorage.setItem("last_payment", JSON.stringify(next));
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Refund failed. Please try again.");
    } finally {
      setRefunding(false);
    }
  }

  if (!ready) return null;

  if (!receipt) {
    return (
      <div className="space-y-4">
        <p className="text-muted-foreground">No recent purchase to show.</p>
        <Button asChild>
          <Link href="/products">Browse products</Link>
        </Button>
      </div>
    );
  }

  const { payment, product } = receipt;
  const status = STATUS_META[payment.status];
  const purchasedAt = new Date(payment.created_at).toLocaleString();
  const refunded = payment.status === "refunded";
  const captured = payment.status === "captured";

  return (
    <Card className="max-w-xl animate-pop-in shadow-brand">
      <CardHeader className="items-center text-center">
        <span
          className={`mb-1 flex h-14 w-14 items-center justify-center rounded-full text-3xl ${
            refunded ? "bg-muted text-muted-foreground" : "bg-success text-success-foreground"
          }`}
          aria-hidden
        >
          {refunded ? "↩" : "✓"}
        </span>
        <CardTitle className="text-2xl font-extrabold">
          {refunded ? "Payment refunded" : "You’re all set! 🎉"}
        </CardTitle>
        <CardDescription>
          {refunded ? (
            <>Your payment for <span className="font-semibold text-foreground">{product.title}</span> was refunded.</>
          ) : (
            <><span className="font-semibold text-foreground">{product.title}</span> is yours. Game on!</>
          )}
        </CardDescription>
      </CardHeader>
      <CardContent className="space-y-3">
        <Row label="Payment ID" value={`#${payment.payment_id}`} />
        {payment.order_id != null && <Row label="Order ID" value={`#${payment.order_id}`} />}
        <Row label="Product" value={product.title} />
        <Row label="Region" value={locationLabel(product.location)} />
        <Row label="Method" value={methodLabel(payment.method)} />
        <Row
          label="Status"
          value={
            <span className={`rounded-full px-2 py-0.5 text-xs font-bold ${status.className}`}>
              {status.label}
            </span>
          }
        />
        <Row label="Date" value={purchasedAt} />
        <Row
          label="Amount"
          value={
            <span className="rounded-brand bg-highlight px-2 py-0.5 font-extrabold text-highlight-foreground">
              {formatMoney(payment.amount, payment.currency)}
            </span>
          }
        />
        {error && <p className="text-sm font-semibold text-destructive">{error}</p>}
      </CardContent>
      <CardFooter className="flex flex-col items-stretch gap-3 sm:flex-row sm:items-center">
        <Button asChild className="font-bold">
          <Link href="/products">Keep shopping →</Link>
        </Button>
        {captured && (
          <Button variant="outline" onClick={handleRefund} disabled={refunding}>
            {refunding ? "Refunding…" : "Refund this payment"}
          </Button>
        )}
      </CardFooter>
    </Card>
  );
}

export default function ReceiptPage() {
  return (
    <AuthGuard>
      <SiteHeader />
      <main className="container py-8">
        <ReceiptView />
      </main>
    </AuthGuard>
  );
}
