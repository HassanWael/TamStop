"use client";

import { useEffect, useState } from "react";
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
import { Skeleton } from "@/components/ui/skeleton";
import { api, ApiError } from "@/lib/api";
import { locationLabel } from "@/lib/locations";
import type { Product } from "@/lib/types";

function ProductDetails({ id }: { id: number }) {
  const router = useRouter();
  const [product, setProduct] = useState<Product | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [buying, setBuying] = useState(false);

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

  async function handleBuy() {
    if (!product) return;
    setBuying(true);
    setError(null);
    try {
      const order = await api.createOrder(product.id);
      // Carry the order + product to the receipt page (survives a same-tab refresh).
      sessionStorage.setItem("last_order", JSON.stringify({ order, product }));
      router.push("/receipt");
    } catch {
      setError("Purchase failed. Please try again.");
      setBuying(false);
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
      <CardContent>
        <span className="inline-block rounded-brand bg-highlight px-3 py-1.5 text-3xl font-extrabold text-highlight-foreground">
          ${product.price.toFixed(2)}
        </span>
      </CardContent>
      <CardFooter className="flex flex-col items-stretch gap-3 sm:flex-row sm:items-center">
        <Button onClick={handleBuy} disabled={buying} size="lg" className="font-bold">
          {buying ? "Processing…" : "Buy now 🎮"}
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
