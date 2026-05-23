import {
  Area,
  AreaChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent } from "@/components/ui/card";
import { cn, formatPct, formatPrice } from "@/lib/utils";
import type { Company, StockSnapshot } from "@/lib/types";
import { ArrowDownRight, ArrowUpRight, Minus } from "lucide-react";

function sentimentVariant(s?: string) {
  if (s === "bullish") return "success" as const;
  if (s === "bearish") return "destructive" as const;
  return "muted" as const;
}

function changeColor(n?: number) {
  if (n === undefined) return "text-muted-foreground";
  if (n > 0) return "text-success";
  if (n < 0) return "text-destructive";
  return "text-muted-foreground";
}

function ChangeIcon({ n }: { n?: number }) {
  if (n === undefined) return <Minus className="h-3.5 w-3.5" />;
  if (n > 0) return <ArrowUpRight className="h-3.5 w-3.5" />;
  if (n < 0) return <ArrowDownRight className="h-3.5 w-3.5" />;
  return <Minus className="h-3.5 w-3.5" />;
}

export function CompanyCard({
  company,
  snapshot,
}: {
  company: Company;
  snapshot?: StockSnapshot;
}) {
  const sentiment = company.social_buzz?.sentiment;
  const positive = (snapshot?.return_1y_pct ?? 0) >= 0;

  return (
    <Card className="overflow-hidden transition-all hover:border-primary/40 hover:shadow-lg hover:shadow-primary/5">
      <CardContent className="p-0">
        <div className="flex items-start justify-between gap-3 p-5 pb-3">
          <div>
            <div className="flex items-center gap-2">
              <span className="font-mono text-sm font-semibold text-primary">
                {company.ticker}
              </span>
              {snapshot?.exchange && snapshot.exchange !== "MOCK" && (
                <Badge variant="outline" className="text-[10px]">
                  {snapshot.exchange}
                </Badge>
              )}
              {sentiment && (
                <Badge variant={sentimentVariant(sentiment)}>
                  {sentiment}
                </Badge>
              )}
            </div>
            <div className="mt-1 text-base font-semibold leading-tight">
              {company.name}
            </div>
          </div>
          <div className="text-right">
            <div className="font-mono text-lg font-semibold tabular-nums">
              {formatPrice(snapshot?.last_price, snapshot?.currency)}
            </div>
            <div
              className={cn(
                "flex items-center justify-end gap-1 text-xs font-medium tabular-nums",
                changeColor(snapshot?.day_change_pct),
              )}
            >
              <ChangeIcon n={snapshot?.day_change_pct} />
              {formatPct(snapshot?.day_change_pct)}
              <span className="text-muted-foreground"> today</span>
            </div>
          </div>
        </div>

        {snapshot && snapshot.history.length > 0 && (
          <div className="h-20 px-1">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={snapshot.history}>
                <defs>
                  <linearGradient id={`g-${snapshot.ticker}`} x1="0" y1="0" x2="0" y2="1">
                    <stop
                      offset="0%"
                      stopColor={positive ? "hsl(142 71% 45%)" : "hsl(0 63% 50%)"}
                      stopOpacity={0.4}
                    />
                    <stop
                      offset="100%"
                      stopColor={positive ? "hsl(142 71% 45%)" : "hsl(0 63% 50%)"}
                      stopOpacity={0}
                    />
                  </linearGradient>
                </defs>
                <XAxis dataKey="date" hide />
                <YAxis hide domain={["dataMin", "dataMax"]} />
                <Tooltip
                  contentStyle={{
                    background: "hsl(var(--card))",
                    border: "1px solid hsl(var(--border))",
                    borderRadius: 8,
                    fontSize: 12,
                  }}
                  labelStyle={{ color: "hsl(var(--muted-foreground))" }}
                  formatter={(v: number) => [formatPrice(v, snapshot.currency), "Close"]}
                />
                <Area
                  type="monotone"
                  dataKey="close"
                  stroke={positive ? "hsl(142 71% 45%)" : "hsl(0 63% 50%)"}
                  strokeWidth={1.5}
                  fill={`url(#g-${snapshot.ticker})`}
                />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        )}

        <div className="grid grid-cols-3 gap-2 border-t border-border/60 p-4 text-xs">
          <Metric label="1M" value={snapshot?.return_1m_pct} />
          <Metric label="6M" value={snapshot?.return_6m_pct} />
          <Metric label="1Y" value={snapshot?.return_1y_pct} />
        </div>

        {company.social_buzz?.summary && (
          <div className="border-t border-border/60 bg-secondary/40 p-4 text-xs text-muted-foreground">
            <div className="mb-1 text-[10px] font-semibold uppercase tracking-wider text-foreground/70">
              X / Social buzz
            </div>
            {company.social_buzz.summary}
          </div>
        )}
      </CardContent>
    </Card>
  );
}

function Metric({ label, value }: { label: string; value?: number }) {
  return (
    <div>
      <div className="text-[10px] font-medium uppercase tracking-wider text-muted-foreground">
        {label}
      </div>
      <div
        className={cn(
          "mt-0.5 font-mono text-sm font-semibold tabular-nums",
          changeColor(value),
        )}
      >
        {formatPct(value)}
      </div>
    </div>
  );
}
