import { cn } from "@/lib/utils";
import {
  Brain,
  Globe,
  HelpCircle,
  LineChart,
  Sparkles,
  User,
} from "lucide-react";

type Step = { node: string; message: string; ts: number };

const ICONS: Record<string, React.ComponentType<{ className?: string }>> = {
  system: Sparkles,
  expert: Brain,
  research: Globe,
  stock_research: LineChart,
  recommend: Sparkles,
  clarify: HelpCircle,
  user: User,
};

const LABELS: Record<string, string> = {
  system: "System",
  expert: "Stock Expert Agent",
  research: "Research Agent",
  stock_research: "Stock Research Agent",
  recommend: "Recommendation",
  clarify: "Clarification",
  user: "You",
};

export function AgentTimeline({
  steps,
  loading,
}: {
  steps: Step[];
  loading: boolean;
}) {
  return (
    <ol className="space-y-3">
      {steps.map((s, idx) => {
        const Icon = ICONS[s.node] ?? Sparkles;
        const isUser = s.node === "user";
        return (
          <li
            key={`${idx}-${s.ts}`}
            className={cn(
              "group flex items-start gap-3 animate-fade-in",
              isUser && "flex-row-reverse",
            )}
          >
            <div
              className={cn(
                "flex h-8 w-8 shrink-0 items-center justify-center rounded-full border",
                isUser
                  ? "border-accent/40 bg-accent/15 text-accent"
                  : "border-primary/30 bg-primary/10 text-primary",
              )}
            >
              <Icon className="h-4 w-4" />
            </div>
            <div
              className={cn(
                "rounded-lg border border-border/60 bg-card/50 px-3 py-2 text-sm leading-relaxed shadow-sm",
                isUser && "bg-accent/10 border-accent/30 text-foreground",
              )}
            >
              <div className="text-[10px] font-semibold uppercase tracking-wider text-muted-foreground">
                {LABELS[s.node] ?? s.node}
              </div>
              <div className="mt-0.5">{s.message}</div>
            </div>
          </li>
        );
      })}
      {loading && (
        <li className="flex items-center gap-2 pl-11 text-xs text-muted-foreground">
          <span className="h-1.5 w-1.5 rounded-full bg-primary animate-pulse-dot" />
          <span className="h-1.5 w-1.5 rounded-full bg-primary animate-pulse-dot [animation-delay:200ms]" />
          <span className="h-1.5 w-1.5 rounded-full bg-primary animate-pulse-dot [animation-delay:400ms]" />
          <span className="ml-2">agents thinking…</span>
        </li>
      )}
    </ol>
  );
}
