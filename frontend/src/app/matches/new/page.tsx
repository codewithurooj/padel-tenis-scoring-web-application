"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import CreateMatchForm from "@/components/CreateMatchForm";
import { createMatch, type CreateMatchRequest } from "@/lib/api-client";

export default function CreateMatchPage() {
  const router = useRouter();

  async function handleSubmit(payload: CreateMatchRequest) {
    const match = await createMatch(payload);
    router.push(`/matches/${match.id}`);
  }

  return (
    <div className="flex flex-1 flex-col">
      <header className="sticky top-0 z-10 border-b border-ink-700 bg-ink-950/95 px-5 pb-4 pt-6 backdrop-blur">
        <div className="mx-auto flex w-full max-w-4xl items-center gap-3">
          <Link
            href="/"
            className="flex min-h-[44px] min-w-[44px] items-center justify-center rounded-full text-2xl text-chalk-300 active:bg-ink-800"
            aria-label="Back to matches"
          >
            ‹
          </Link>
          <h1 className="font-display text-3xl font-bold text-chalk-50">New Match</h1>
        </div>
      </header>

      <main className="mx-auto w-full max-w-4xl flex-1 px-5 py-6">
        <CreateMatchForm onSubmit={handleSubmit} />
      </main>
    </div>
  );
}
