import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Sparkles, TrendingDown, TrendingUp, Minus } from "lucide-react";
import { cn } from "@/lib/utils";
import type { Pick } from "@/lib/types";

function stanceConfig(stance: string) {
  switch (stance.toUpperCase()) {
    case "BUY":
      return {
        label: "BUY",
        Icon: TrendingUp,
        ring: "ring-success/50 bg-success/10 text-success",
        variant: "success" as const,
      };
    case "SELL":
      return {
        label: "SELL",
        Icon: TrendingDown,
        ring: "ring-destructive/50 bg-destructive/10 text-destructive",
        variant: "destructive" as const,
      };
    default:
      return {
        label: "HOLD",
        Icon: Minus,
        ring: "ring-warning/50 bg-warning/10 text-warning",
        variant: "warning" as const,
      };
  }
}

export function RecommendationPanel({
  summary,
  picks,
}: {
  summary: string;
  picks: Pick[];
}) {
  return (
    <Card className="border-primary/40 bg-gradient-to-br from-primary/10 via-card/60 to-accent/10 shadow-xl shadow-primary/10">
      <CardHeader className="flex flex-row items-start gap-3 space-y-0">
        <div className="flex h-10 w-10 items-center justify-center rounded-full bg-primary/15 text-primary">
          <Sparkles className="h-5 w-5" />
        </div>
        <div>
          <CardTitle className="text-base">Final recommendation</CardTitle>
          <p className="mt-1 text-sm text-muted-foreground">{summary}</p>
        </div>
      </CardHeader>
      <CardContent>
        <ul className="space-y-3">
          {picks.map((p) => {
            const cfg = stanceConfig(p.stance);
            return (
              <li
                key={p.ticker}
                className="flex items-start gap-3 rounded-lg border border-border/60 bg-card/40 p-3"
              >
                <div
                  className={cn(
                    "flex h-10 w-10 shrink-0 items-center justify-center rounded-full ring-2",
                    cfg.ring,
                  )}
                >
                  <cfg.Icon className="h-5 w-5" />
                </div>
                <div className="min-w-0 flex-1">
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="font-mono text-sm font-bold">{p.ticker}</span>
                    <Badge variant={cfg.variant}>{cfg.label}</Badge>
                    <Badge variant="muted" className="text-[10px]">
                      {p.conviction} conviction
                    </Badge>
                  </div>
                  <p className="mt-1 text-sm text-muted-foreground">{p.rationale}</p>
                </div>
              </li>
            );
          })}
        </ul>
      </CardContent>
    </Card>
  );
}
