export default function ExploreLoading() {
  return (
    <main>
      <div className="border-b border-border bg-surface/40">
        <div className="mx-auto w-full max-w-7xl px-4 py-10 sm:px-6 sm:py-14 lg:px-8">
          <div className="h-4 w-32 animate-pulse rounded-full bg-surface-2" />
          <div className="text-h1 mt-3 h-10 w-2/3 max-w-xl animate-pulse rounded-lg bg-surface-2" />
          <div className="mt-3 h-5 w-full max-w-2xl animate-pulse rounded bg-surface-2/70" />
          <div className="mt-6 h-12 max-w-2xl animate-pulse rounded-xl bg-surface-2" />
        </div>
      </div>

      <div className="mx-auto w-full max-w-7xl px-4 py-6 sm:px-6 lg:px-8">
        <div className="flex flex-wrap gap-2">
          {Array.from({ length: 7 }).map((_, index) => (
            <div
              key={index}
              className="h-9 w-24 animate-pulse rounded-full bg-surface-2"
            />
          ))}
        </div>
      </div>

      <div className="mx-auto w-full max-w-7xl px-4 pb-16 pt-4 sm:px-6 sm:pb-20 lg:px-8">
        <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
          {Array.from({ length: 6 }).map((_, index) => (
            <div
              key={index}
              className="overflow-hidden rounded-xl border border-border bg-surface"
            >
              <div className="aspect-[4/3] animate-pulse bg-surface-2" />
              <div className="space-y-3 p-4">
                <div className="h-4 w-2/3 animate-pulse rounded bg-surface-2" />
                <div className="h-3 w-full animate-pulse rounded bg-surface-2/70" />
                <div className="h-3 w-1/2 animate-pulse rounded bg-surface-2/70" />
              </div>
            </div>
          ))}
        </div>
      </div>
    </main>
  );
}