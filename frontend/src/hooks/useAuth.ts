"use client";

import { useCallback } from "react";
import { useRouter } from "next/navigation";

import { clearToken } from "@/lib/auth";

export function useAuth() {
  const router = useRouter();

  const logout = useCallback(() => {
    clearToken();
    router.replace("/login");
  }, [router]);

  return { logout };
}
