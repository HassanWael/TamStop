"use client";

import { Suspense, useEffect, useRef, useState } from "react";
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";

import { AuthGuard } from "@/components/auth-guard";
import { SiteHeader } from "@/components/site-header";
import { Button } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { api, ApiError } from "@/lib/api";
import type { Product } from "@/lib/types";

function ReturnHandler() {
  const router = useRouter();
  const paymentId = Number(useSearchParams().get("payment_id"));
  const [error, setError] = useState<string | null>(null);
  // Strict-mode mounts effects twice in dev; guard so we capture only once.
  const started = useRef(false);

  useEffect(() => {
    if (started.current) return;
    started.current = true;
    if (!Number.isFinite(paymentId)) {
      setError("Missing payment reference.");
      return;
    }

    let active = true;
    (async () => {
      try {
        const payment = await api.capturePayment(paymentId);
        if (!active) return;
        if (payment.status === "captured") {
          let product: Product | null = null;
          const raw = sessionStorage.getItem("pending_product");
          if (raw) {
            try {
              product = JSON.parse(raw) as Product;
            } catch {
              product = null;
            }
          }
          if (!product) product = await api.getProduct(payment.product_id);
          sessionStorage.setItem("last_payment", JSON.stringify({ payment, product }));
          sessionStorage.removeItem("pending_product");
          router.replace("/receipt");
        } else {
          setError("Payment was not completed. You can try again from the product page.");
        }
      } catch (err) {
        if (active) {
          setError(err instanceof ApiError ? err.message : "Could not finalize payment.");
        }
      }
    })();
    return () => {
      active = false;
    };
  }, [paymentId, router]);

  if (error) {
    return (
      <Card className="max-w-md animate-pop-in shadow-brand">
        <CardHeader className="text-center">
          <CardTitle className="text-2xl font-extrabold">Payment not completed</CardTitle>
          <CardDescription>{error}</CardDescription>
        </CardHeader>
        <CardContent className="flex justify-center">
          <Button asChild>
            <Link href="/products">Back to products</Link>
          </Button>
        </CardContent>
      </Card>
    );
  }

  return (
    <Card className="max-w-md animate-pop-in shadow-brand">
      <CardHeader className="text-center">
        <CardTitle className="text-2xl font-extrabold">Finalizing your payment…</CardTitle>
        <CardDescription>Confirming with the provider, one moment.</CardDescription>
      </CardHeader>
      <CardContent>
        <Skeleton className="h-10 w-full" />
      </CardContent>
    </Card>
  );
}

export default function PayReturnPage() {
  return (
    <AuthGuard>
      <SiteHeader />
      <main className="container py-8">
        <Suspense fallback={null}>
          <ReturnHandler />
        </Suspense>
      </main>
    </AuthGuard>
  );
}
