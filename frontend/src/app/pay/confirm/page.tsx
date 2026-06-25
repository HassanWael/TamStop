"use client";

import { Suspense, useState } from "react";
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";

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
import type { Product } from "@/lib/types";

function HostedCheckout() {
  const router = useRouter();
  const ref = useSearchParams().get("ref");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function resolveProduct(productId: number): Promise<Product> {
    const raw = sessionStorage.getItem("pending_product");
    if (raw) {
      try {
        return JSON.parse(raw) as Product;
      } catch {
        /* fall through to a fetch */
      }
    }
    return api.getProduct(productId);
  }

  async function decide(approve: boolean) {
    if (!ref) return;
    setBusy(true);
    setError(null);
    try {
      const payment = await api.mockConfirmPayment(ref, approve);
      if (payment.status === "captured") {
        const product = await resolveProduct(payment.product_id);
        sessionStorage.setItem("last_payment", JSON.stringify({ payment, product }));
        sessionStorage.removeItem("pending_product");
        router.replace("/receipt");
      } else {
        setError("Payment was not completed. You can try again from the product page.");
        setBusy(false);
      }
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not complete payment.");
      setBusy(false);
    }
  }

  if (!ref) {
    return (
      <div className="space-y-4">
        <p className="text-destructive">Missing payment reference.</p>
        <Button asChild variant="outline">
          <Link href="/products">Back to products</Link>
        </Button>
      </div>
    );
  }

  return (
    <Card className="max-w-md animate-pop-in shadow-brand">
      <CardHeader className="text-center">
        <span className="mx-auto mb-1 flex h-12 w-12 items-center justify-center rounded-full bg-secondary text-2xl">
          🔐
        </span>
        <CardTitle className="text-2xl font-extrabold">Complete your payment</CardTitle>
        <CardDescription>
          Simulated provider checkout (sandbox). In production this is the PSP&rsquo;s
          own hosted page; approving here triggers a signed webhook back to the store.
        </CardDescription>
      </CardHeader>
      <CardContent>
        <p className="break-all rounded-brand bg-muted px-3 py-2 text-center text-sm text-muted-foreground">
          Ref: {ref}
        </p>
        {error && <p className="mt-3 text-sm font-semibold text-destructive">{error}</p>}
      </CardContent>
      <CardFooter className="flex flex-col items-stretch gap-3 sm:flex-row">
        <Button onClick={() => decide(true)} disabled={busy} size="lg" className="font-bold">
          {busy ? "Confirming…" : "Approve payment ✅"}
        </Button>
        <Button
          onClick={() => decide(false)}
          disabled={busy}
          variant="outline"
          size="lg"
        >
          Cancel
        </Button>
      </CardFooter>
    </Card>
  );
}

export default function PayConfirmPage() {
  return (
    <AuthGuard>
      <SiteHeader />
      <main className="container py-8">
        <Suspense fallback={null}>
          <HostedCheckout />
        </Suspense>
      </main>
    </AuthGuard>
  );
}
