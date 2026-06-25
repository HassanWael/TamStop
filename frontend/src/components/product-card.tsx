import Link from "next/link";

import {
  Card,
  CardDescription,
  CardFooter,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { LOCATIONS } from "@/lib/locations";
import { currencyForLocation, formatMoney } from "@/lib/payments";
import type { Product } from "@/lib/types";

export function ProductCard({ product }: { product: Product }) {
  const region = LOCATIONS[product.location];

  return (
    <Link
      href={`/products/${product.id}`}
      className="group block rounded-lg focus:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2"
    >
      <Card className="flex h-full flex-col transition-all duration-brand hover:-translate-y-1 hover:border-primary hover:shadow-brand">
        <CardHeader className="flex-1">
          <div className="flex items-start justify-between gap-2">
            <CardTitle className="text-xl font-extrabold transition-colors duration-brand group-hover:text-primary">
              {product.title}
            </CardTitle>
            <span
              className="inline-flex shrink-0 items-center gap-1 rounded-full border border-border bg-secondary px-2.5 py-0.5 text-xs font-semibold text-secondary-foreground"
              title={region.label}
            >
              <span aria-hidden>{region.flag}</span>
              {region.short}
            </span>
          </div>
          <CardDescription className="line-clamp-2">{product.description}</CardDescription>
        </CardHeader>
        <CardFooter className="items-center justify-between">
          <span className="rounded-brand bg-highlight px-2.5 py-1 text-lg font-extrabold text-highlight-foreground">
            {formatMoney(product.price, currencyForLocation(product.location))}
          </span>
          <span className="text-sm font-semibold text-primary opacity-0 transition-opacity duration-brand group-hover:opacity-100">
            View →
          </span>
        </CardFooter>
      </Card>
    </Link>
  );
}
