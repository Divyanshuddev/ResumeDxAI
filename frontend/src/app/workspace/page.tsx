"use client";

import { useEffect } from "react";
import { useRouter } from "next/navigation";
import { Loader2 } from "lucide-react";
import { resumesApi } from "@/services/api";

export default function WorkspaceIndexPage() {
  const router = useRouter();

  useEffect(() => {
    resumesApi
      .list(1, 0)
      .then(async (items) => {
        if (items.length > 0) {
          router.replace(`/workspace/${items[0].id}`);
          return;
        }
        const created = await resumesApi.create({ title: "My AI Resume", template_id: "modern" });
        router.replace(`/workspace/${created.id}`);
      })
      .catch(() => {
        router.replace("/login");
      });
  }, [router]);

  return (
    <div className="bg-tech-grid flex min-h-screen items-center justify-center bg-background">
      <Loader2 className="h-7 w-7 animate-spin text-orange-500" />
    </div>
  );
}
