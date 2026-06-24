"use client";

import { useEffect, useState } from "react";

import { AuthGuard } from "@/components/auth-guard";
import { LocationFilter, type LocationFilterValue } from "@/components/location-filter";
import { PaginationControls } from "@/components/pagination-controls";
import { ProductCard } from "@/components/product-card";
import { SiteHeader } from "@/components/site-header";
import { Skeleton } from "@/components/ui/skeleton";
import { api } from "@/lib/api";
import type { ProductPage } from "@/lib/types";

const PAGE_SIZE = 9;

function ProductsView() {
  const [page, setPage] = useState(1);
  const [location, setLocation] = useState<LocationFilterValue>("ALL");
  const [data, setData] = useState<ProductPage | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    setLoading(true);
    setError(null);
    api
      .getProducts(page, PAGE_SIZE, location === "ALL" ? undefined : location)
      .then((result) => {
        if (active) setData(result);
      })
      .catch(() => {
        if (active) setError("Failed to load products.");
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [page, location]);

  const totalPages = data ? Math.max(1, Math.ceil(data.total / PAGE_SIZE)) : 1;

  function handleLocationChange(value: LocationFilterValue) {
    setLocation(value);
    setPage(1);
  }

  return (
    <main className="container py-8">
      <div className="mb-6 flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <h1 className="text-2xl font-extrabold sm:text-3xl">Pick your next item 🍅</h1>
          <p className="text-sm text-muted-foreground">
            Fresh drops from across the region — grab what catches your eye.
          </p>
        </div>
        <LocationFilter value={location} onChange={handleLocationChange} />
      </div>

      {error && <p className="mb-4 text-sm text-destructive">{error}</p>}

      {loading ? (
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {Array.from({ length: PAGE_SIZE }).map((_, index) => (
            <Skeleton key={index} className="h-40 w-full" />
          ))}
        </div>
      ) : data && data.items.length > 0 ? (
        <>
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
            {data.items.map((product) => (
              <ProductCard key={product.id} product={product} />
            ))}
          </div>
          <div className="mt-8">
            <PaginationControls page={page} totalPages={totalPages} onPageChange={setPage} />
          </div>
        </>
      ) : (
        <div className="flex flex-col items-center gap-2 py-16 text-center">
          <span className="text-5xl" aria-hidden>
            🍅
          </span>
          <p className="font-semibold">Nothing here yet.</p>
          <p className="text-sm text-muted-foreground">
            No games in this region right now — try another location.
          </p>
        </div>
      )}
    </main>
  );
}

export default function ProductsPage() {
  return (
    <AuthGuard>
      <SiteHeader />
      <ProductsView />
    </AuthGuard>
  );
}
