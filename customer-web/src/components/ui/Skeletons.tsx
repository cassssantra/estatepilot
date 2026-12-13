export function PropertyCardSkeleton() {
  return (
    <div className="overflow-hidden rounded-3xl border border-white/10 bg-deep" aria-hidden>
      <div className="skeleton aspect-[4/3]" />
      <div className="space-y-3 p-5">
        <div className="skeleton h-4 w-2/3 rounded" />
        <div className="skeleton h-3 w-1/3 rounded" />
        <div className="skeleton h-3 w-full rounded" />
      </div>
    </div>
  );
}

export function GridSkeleton({ count = 3 }: { count?: number }) {
  return (
    <div className="grid gap-6 sm:grid-cols-2 lg:grid-cols-3" aria-busy="true" aria-label="Loading properties">
      {Array.from({ length: count }).map((_, i) => (
        <PropertyCardSkeleton key={i} />
      ))}
    </div>
  );
}

export function SlotsSkeleton() {
  return (
    <div className="mt-5 space-y-5" aria-busy="true" aria-label="Loading available times">
      {[0, 1].map((d) => (
        <div key={d}>
          <div className="skeleton mb-3 h-4 w-28 rounded" />
          <div className="flex flex-wrap gap-2">
            {[0, 1, 2, 3].map((i) => (
              <div key={i} className="skeleton h-9 w-20 rounded-full" />
            ))}
          </div>
        </div>
      ))}
    </div>
  );
}

export function DetailSkeleton() {
  return (
    <div className="container-x pb-24 pt-32" aria-busy="true" aria-label="Loading property">
      <div className="skeleton aspect-[16/8] rounded-3xl" />
      <div className="mt-10 grid gap-10 lg:grid-cols-[1fr_380px]">
        <div className="space-y-4">
          <div className="skeleton h-4 w-24 rounded" />
          <div className="skeleton h-10 w-2/3 rounded" />
          <div className="skeleton h-8 w-40 rounded" />
          <div className="skeleton h-24 w-full rounded-2xl" />
        </div>
        <div className="skeleton h-72 rounded-3xl" />
      </div>
    </div>
  );
}
