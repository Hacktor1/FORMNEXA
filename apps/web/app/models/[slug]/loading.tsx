export default function ModelDetailLoading() {
  return (
    <main className="mx-auto w-full max-w-7xl px-4 py-10 sm:px-6 lg:px-8">
      <div className="h-4 w-40 animate-pulse rounded-full bg-surface-2" />
      <div className="mt-8 grid gap-8 lg:grid-cols-[minmax(0,1.25fr)_minmax(0,1fr)]">
        <div className="aspect-[4/3] animate-pulse rounded-xl bg-surface-2" />
        <div className="space-y-3">
          <div className="h-8 w-2/3 animate-pulse rounded-lg bg-surface-2" />
          <div className="h-4 w-1/3 animate-pulse rounded bg-surface-2" />
          <div className="h-24 w-full animate-pulse rounded bg-surface-2/70" />
          <div className="h-24 w-full animate-pulse rounded bg-surface-2/70" />
        </div>
      </div>
    </main>
  );
}