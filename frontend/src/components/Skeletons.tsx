"use client";

export function DashboardSkeleton() {
  return (
    <div className="space-y-4">
      {[1, 2, 3].map((row) => (
        <div
          key={row}
          className="rounded-xl border border-[#DCEAF5] bg-[#FFFFFF] p-4 shadow-xs"
        >
          <div className="flex items-center justify-between gap-4">
            <div className="space-y-2 flex-1">
              <div className="h-4 w-48 rounded bg-[#E6F1FA] animate-pulse" />
              <div className="h-3 w-72 max-w-full rounded bg-[#E6F1FA] animate-pulse" />
            </div>
            <div className="h-6 w-24 rounded-full bg-[#E6F1FA] animate-pulse" />
          </div>
        </div>
      ))}
    </div>
  );
}

export function ProjectGridSkeleton({ count = 6 }: { count?: number }) {
  return (
    <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
      {Array.from({ length: count }).map((_, idx) => (
        <div
          key={idx}
          className="rounded-2xl border border-[#DCEAF5] bg-[#FFFFFF] p-5 shadow-xs space-y-4"
        >
          <div className="flex items-start justify-between gap-3">
            <div className="space-y-2 flex-1">
              <div className="h-5 w-3/4 rounded bg-[#E6F1FA] animate-pulse" />
              <div className="h-3 w-1/2 rounded bg-[#E6F1FA] animate-pulse" />
            </div>
            <div className="h-6 w-20 rounded-full bg-[#E6F1FA] animate-pulse" />
          </div>
          <div className="space-y-2">
            <div className="h-3 w-full rounded bg-[#E6F1FA] animate-pulse" />
            <div className="h-3 w-5/6 rounded bg-[#E6F1FA] animate-pulse" />
          </div>
          <div className="flex items-center justify-between pt-2 border-t border-[#E6F1FA]">
            <div className="h-3 w-24 rounded bg-[#E6F1FA] animate-pulse" />
            <div className="h-8 w-20 rounded-lg bg-[#E6F1FA] animate-pulse" />
          </div>
        </div>
      ))}
    </div>
  );
}

export function DetailWorkspaceSkeleton() {
  return (
    <div className="space-y-5">
      <div className="rounded-2xl border border-[#DCEAF5] bg-[#FFFFFF] p-6 shadow-xs space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div className="space-y-2 flex-1 min-w-[200px]">
            <div className="h-6 w-64 max-w-full rounded bg-[#E6F1FA] animate-pulse" />
            <div className="h-4 w-96 max-w-full rounded bg-[#E6F1FA] animate-pulse" />
          </div>
          <div className="flex gap-2">
            <div className="h-9 w-28 rounded-lg bg-[#E6F1FA] animate-pulse" />
            <div className="h-9 w-32 rounded-lg bg-[#E6F1FA] animate-pulse" />
          </div>
        </div>
        <div className="grid gap-3 sm:grid-cols-3 pt-2">
          {[1, 2, 3].map((card) => (
            <div key={card} className="h-20 rounded-xl bg-[#E6F1FA]/70 animate-pulse" />
          ))}
        </div>
      </div>
      <div className="rounded-2xl border border-[#DCEAF5] bg-[#FFFFFF] p-6 shadow-xs space-y-3">
        <div className="h-5 w-44 rounded bg-[#E6F1FA] animate-pulse" />
        <div className="h-4 w-full rounded bg-[#E6F1FA] animate-pulse" />
        <div className="h-4 w-11/12 rounded bg-[#E6F1FA] animate-pulse" />
        <div className="h-4 w-4/5 rounded bg-[#E6F1FA] animate-pulse" />
      </div>
    </div>
  );
}
