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
import { locationLabel } from "@/lib/locations";
import type { Order, Product } from "@/lib/types";

interface Receipt {
  order: Order;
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

  useEffect(() => {
    const raw = sessionStorage.getItem("last_order");
    if (raw) {
      try {
        setReceipt(JSON.parse(raw) as Receipt);
      } catch {
        setReceipt(null);
      }
    }
    setReady(true);
  }, []);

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

  const { order, product } = receipt;
  const purchasedAt = new Date(order.created_at).toLocaleString();

  return (
    <Card className="max-w-xl animate-pop-in shadow-brand">
      <CardHeader className="items-center text-center">
        <span
          className="mb-1 flex h-14 w-14 items-center justify-center rounded-full bg-success text-3xl text-success-foreground"
          aria-hidden
        >
          ✓
        </span>
        <CardTitle className="text-2xl font-extrabold">You&rsquo;re all set! 🎉</CardTitle>
        <CardDescription>
          <span className="font-semibold text-foreground">{product.title}</span> is yours. Game on!
        </CardDescription>
      </CardHeader>
      <CardContent className="space-y-3">
        <Row label="Order ID" value={`#${order.order_id}`} />
        <Row label="Product" value={product.title} />
        <Row label="Description" value={product.description} />
        <Row label="Region" value={locationLabel(product.location)} />
        <Row label="Purchase date" value={purchasedAt} />
        <Row
          label="Paid"
          value={
            <span className="rounded-brand bg-highlight px-2 py-0.5 font-extrabold text-highlight-foreground">
              ${order.price.toFixed(2)}
            </span>
          }
        />
      </CardContent>
      <CardFooter>
        <Button asChild className="font-bold">
          <Link href="/products">Keep shopping →</Link>
        </Button>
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
