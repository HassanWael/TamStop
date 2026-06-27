"use client";

import { useEffect, useState } from "react";
import Link from "next/link";

import { Button } from "@/components/ui/button";
import { useAuth } from "@/hooks/useAuth";
import { isAdmin } from "@/lib/auth";

export function SiteHeader() {
  const { logout } = useAuth();
  // Resolved after mount so server and client render the same initial markup.
  const [admin, setAdmin] = useState(false);
  useEffect(() => setAdmin(isAdmin()), []);

  return (
    <header className="sticky top-0 z-40 border-b border-border/70 bg-background/80 backdrop-blur supports-[backdrop-filter]:bg-background/60">
      <div className="container flex h-16 items-center justify-between">
        <Link href="/products" className="group flex items-center gap-2 text-lg font-extrabold">
          <span className="tomato-bob text-2xl" aria-hidden>
            🍅
          </span>
          <span>
            Tamatem <span className="text-primary">Store</span>
          </span>
        </Link>
        <div className="flex items-center gap-2">
          {admin && (
            <Button variant="ghost" size="sm" asChild>
              <Link href="/admin">Admin</Link>
            </Button>
          )}
          <Button variant="ghost" size="sm" asChild>
            <Link href="/profile">Profile</Link>
          </Button>
          <Button variant="outline" size="sm" onClick={logout}>
            Log out
          </Button>
        </div>
      </div>
    </header>
  );
}
