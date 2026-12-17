import type { LucideIcon } from "lucide-react";

interface PlaceholderCardProps {
  title: string;
  description: string;
  icon: LucideIcon;
  phaseNote?: string;
}

export function PlaceholderCard({
  title,
  description,
  icon: Icon,
  phaseNote = "Scheduled for upcoming phase",
}: PlaceholderCardProps) {
  return (
    <div className="rounded-xl border border-slate-800 bg-slate-900/60 p-6">
      <div className="flex items-start gap-4">
        <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-lg bg-slate-800 text-indigo-400">
          <Icon className="h-5 w-5" />
        </div>
        <div className="space-y-1.5">
          <h3 className="text-base font-semibold text-slate-100">{title}</h3>
          <p className="text-sm text-slate-400">{description}</p>
          <span className="inline-block rounded-md border border-slate-700 bg-slate-800/80 px-2.5 py-0.5 text-xs font-medium text-slate-300">
            {phaseNote}
          </span>
        </div>
      </div>
    </div>
  );
}
