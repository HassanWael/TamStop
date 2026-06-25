"use client";

import { useEffect, useRef, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";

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
import { Label } from "@/components/ui/label";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { Skeleton } from "@/components/ui/skeleton";
import { api, ApiError } from "@/lib/api";
import { locationLabel } from "@/lib/locations";
import { formatMoney, isAsyncMethod, methodLabel } from "@/lib/payments";
import type { Currency, PaymentMethod, Product } from "@/lib/types";

function ProductDetails({ id }: { id: number }) {
  const router = useRouter();
  const [product, setProduct] = useState<Product | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [paying, setPaying] = useState(false);

  // Region-aware payment options, loaded once the product (hence its region) is known.
  const [currency, setCurrency] = useState<Currency | null>(null);
  const [methods, setMethods] = useState<PaymentMethod[]>([]);
  const [method, setMethod] = useState<PaymentMethod | "">("");
  // A stable key so retrying the same attempt never double-charges; refreshed
  // whenever the buyer changes their selection.
  const idempotencyKey = useRef<string>("");

  useEffect(() => {
    let active = true;
    setLoading(true);
    setError(null);
    api
      .getProduct(id)
      .then((result) => {
        if (active) setProduct(result);
      })
      .catch((err) => {
        if (active) {
          setError(
            err instanceof ApiError && err.status === 404
              ? "Product not found."
              : "Failed to load product.",
          );
        }
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [id]);

  useEffect(() => {
    if (!product) return;
    let active = true;
    api
      .getPaymentMethods(product.location)
      .then((res) => {
        if (!active) return;
        setCurrency(res.currency);
        setMethods(res.methods);
        setMethod(res.methods[0] ?? "");
      })
      .catch(() => {
        /* leave methods empty; the Pay button stays disabled */
      });
    return () => {
      active = false;
    };
  }, [product]);

  useEffect(() => {
    idempotencyKey.current = crypto.randomUUID();
  }, [method, id]);

  async function handlePay() {
    if (!product || !method) return;
    setPaying(true);
    setError(null);
    try {
      const payment = await api.createPayment(product.id, method, idempotencyKey.current);
      if (payment.status === "captured") {
        sessionStorage.setItem("last_payment", JSON.stringify({ payment, product }));
        router.push("/receipt");
      } else if (payment.status === "requires_action" && payment.next_action_url) {
        // Async method: hand off to the (simulated) hosted checkout page.
        sessionStorage.setItem("pending_product", JSON.stringify(product));
        window.location.href = payment.next_action_url;
      } else if (payment.status === "failed") {
        setError(
          `Payment declined${payment.failure_reason ? ` (${payment.failure_reason})` : ""}.`,
        );
        setPaying(false);
      } else {
        setError("Unexpected payment status. Please try again.");
        setPaying(false);
      }
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Payment failed. Please try again.");
      setPaying(false);
    }
  }

  if (loading) return <Skeleton className="h-64 w-full max-w-2xl" />;

  if (error && !product) {
    return (
      <div className="space-y-4">
        <p className="text-destructive">{error}</p>
        <Button variant="outline" asChild>
          <Link href="/products">Back to products</Link>
        </Button>
      </div>
    );
  }

  if (!product) return null;

  const priceLabel = currency
    ? formatMoney(product.price, currency)
    : product.price.toFixed(2);
  const redirects = method ? isAsyncMethod(method) : false;

  return (
    <Card className="max-w-2xl animate-pop-in shadow-brand">
      <CardHeader>
        <div className="flex items-start justify-between gap-2">
          <CardTitle className="text-2xl font-extrabold">{product.title}</CardTitle>
          <span className="inline-flex shrink-0 items-center gap-1.5 rounded-full border border-border bg-secondary px-3 py-1 text-sm font-semibold text-secondary-foreground">
            {locationLabel(product.location)}
          </span>
        </div>
        <CardDescription className="text-base">{product.description}</CardDescription>
      </CardHeader>
      <CardContent className="space-y-5">
        <span className="inline-block rounded-brand bg-highlight px-3 py-1.5 text-3xl font-extrabold text-highlight-foreground">
          {priceLabel}
        </span>

        <div className="space-y-2">
          <Label htmlFor="payment-method">Payment method</Label>
          <Select
            value={method}
            onValueChange={(v) => setMethod(v as PaymentMethod)}
            disabled={methods.length === 0}
          >
            <SelectTrigger id="payment-method" className="w-full sm:w-[280px]">
              <SelectValue placeholder="Loading methods…" />
            </SelectTrigger>
            <SelectContent>
              {methods.map((m) => (
                <SelectItem key={m} value={m}>
                  {methodLabel(m)}
                  {isAsyncMethod(m) ? " — redirect" : ""}
                </SelectItem>
              ))}
            </SelectContent>
          </Select>
          {redirects && (
            <p className="text-sm text-muted-foreground">
              You&rsquo;ll be redirected to complete this payment, then sent back here.
            </p>
          )}
        </div>
      </CardContent>
      <CardFooter className="flex flex-col items-stretch gap-3 sm:flex-row sm:items-center">
        <Button
          onClick={handlePay}
          disabled={paying || !method}
          size="lg"
          className="font-bold"
        >
          {paying ? "Processing…" : `Pay ${priceLabel} 🎮`}
        </Button>
        <Button variant="outline" size="lg" asChild>
          <Link href="/products">Back</Link>
        </Button>
        {error && <p className="text-sm font-semibold text-destructive">{error}</p>}
      </CardFooter>
    </Card>
  );
}

export default function ProductDetailsPage({ params }: { params: { id: string } }) {
  const id = Number(params.id);
  return (
    <AuthGuard>
      <SiteHeader />
      <main className="container py-8">
        {Number.isNaN(id) ? (
          <p className="text-destructive">Invalid product.</p>
        ) : (
          <ProductDetails id={id} />
        )}
      </main>
    </AuthGuard>
  );
}
