import { useMemo } from "react";
import { AgentTimeline } from "@/components/AgentTimeline";
import { ClarificationCard } from "@/components/ClarificationCard";
import { CompanyCard } from "@/components/CompanyCard";
import { IndustryForm } from "@/components/IndustryForm";
import { RecommendationPanel } from "@/components/RecommendationPanel";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { useStockResearchWs } from "@/hooks/useStockResearchWs";
import { cn } from "@/lib/utils";
import {
  Activity,
  AlertTriangle,
  ArrowUpRight,
  Brain,
  Globe,
  LineChart,
  RotateCcw,
  Sparkles,
} from "lucide-react";

export default function App() {
  const { state, start, sendAnswer, reset } = useStockResearchWs();

  const isBusy =
    state.status === "running" ||
    state.status === "awaiting_input" ||
    state.status === "connecting";

  const hasResults = state.companies.length > 0 || state.recommendation;

  const statusBadge = useMemo(() => {
    switch (state.status) {
      case "idle":
        return { label: "Ready", variant: "muted" as const };
      case "connecting":
        return { label: "Connecting…", variant: "default" as const };
      case "running":
        return { label: "Agents working", variant: "default" as const };
      case "awaiting_input":
        return { label: "Needs your input", variant: "warning" as const };
      case "done":
        return { label: "Complete", variant: "success" as const };
      case "error":
        return { label: "Error", variant: "destructive" as const };
    }
  }, [state.status]);

  return (
    <div className="relative min-h-screen bg-aurora">
      <div className="pointer-events-none absolute inset-0 bg-grid opacity-30" />

      <header className="relative z-10 border-b border-border/40 bg-background/40 backdrop-blur-xl">
        <div className="container flex items-center justify-between py-4">
          <div className="flex items-center gap-3">
            <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-gradient-to-br from-primary to-accent text-primary-foreground shadow-lg shadow-primary/30">
              <LineChart className="h-5 w-5" />
            </div>
            <div>
              <div className="text-sm font-semibold leading-none">
                Stock Research Agent
              </div>
              <div className="mt-1 text-xs text-muted-foreground">
                Multi-agent research powered by LangGraph
              </div>
            </div>
          </div>
          <div className="flex items-center gap-2">
            <Badge variant={statusBadge.variant} className="gap-1">
              <Activity className="h-3 w-3" />
              {statusBadge.label}
            </Badge>
            {hasResults && (
              <Button variant="outline" size="sm" onClick={reset}>
                <RotateCcw className="h-3.5 w-3.5" />
                New search
              </Button>
            )}
          </div>
        </div>
      </header>

      <main className="container relative z-10 max-w-6xl py-8">
        {/* Hero / form */}
        {state.status === "idle" && (
          <section className="mb-10 text-center">
            <Badge variant="default" className="mx-auto mb-4 gap-1">
              <Sparkles className="h-3 w-3" />
              Real-time research across web · X · markets
            </Badge>
            <h1 className="mx-auto max-w-3xl text-4xl font-bold tracking-tight sm:text-5xl">
              Find the next stock to buy with{" "}
              <span className="bg-gradient-to-r from-primary via-accent to-primary bg-clip-text text-transparent">
                an agent team
              </span>
              .
            </h1>
            <p className="mx-auto mt-4 max-w-2xl text-muted-foreground">
              Tell us an industry. Three agents go to work — researching the
              news, gauging social buzz, and pulling stock data — and come back
              with a ranked recommendation.
            </p>
          </section>
        )}

        <section
          className={cn(
            "mx-auto max-w-3xl",
            state.status !== "idle" && "max-w-none",
          )}
        >
          {state.status === "idle" ? (
            <Card className="border-border/40 bg-card/40 backdrop-blur-xl">
              <CardContent className="p-6">
                <IndustryForm onSubmit={start} disabled={isBusy} />
              </CardContent>
            </Card>
          ) : (
            <RunningView
              industry={state.industry}
              steps={state.steps}
              loading={isBusy && state.status !== "awaiting_input"}
              clarifyQuestion={
                state.status === "awaiting_input"
                  ? state.clarifyQuestion
                  : undefined
              }
              onAnswer={sendAnswer}
              industrySummary={state.industrySummary}
              companies={state.companies}
              stocks={state.stocks}
              recommendation={state.recommendation}
              error={state.error}
            />
          )}
        </section>

        <footer className="mt-16 text-center text-xs text-muted-foreground">
          Built with LangGraph · FastAPI · React. Mocks Tavily, xAI, and
          Zerodha by default — flip <code className="font-mono">USE_REAL_*</code>{" "}
          in <code className="font-mono">.env</code> to go live.
        </footer>
      </main>
    </div>
  );
}

function RunningView({
  industry,
  steps,
  loading,
  clarifyQuestion,
  onAnswer,
  industrySummary,
  companies,
  stocks,
  recommendation,
  error,
}: {
  industry: string;
  steps: { node: string; message: string; ts: number }[];
  loading: boolean;
  clarifyQuestion?: string;
  onAnswer: (text: string) => void;
  industrySummary?: string;
  companies: import("@/lib/types").Company[];
  stocks: Record<string, import("@/lib/types").StockSnapshot>;
  recommendation?: { summary: string; picks: import("@/lib/types").Pick[] };
  error?: string;
}) {
  return (
    <div className="grid gap-6 lg:grid-cols-[minmax(0,1fr)_320px]">
      {/* Main column */}
      <div className="min-w-0 space-y-6">
        <Card className="border-border/40 bg-card/40 backdrop-blur-xl">
          <CardHeader className="flex flex-row items-start justify-between gap-3 space-y-0">
            <div>
              <CardTitle className="flex items-center gap-2">
                <Globe className="h-4 w-4 text-primary" />
                Researching{" "}
                <span className="bg-gradient-to-r from-primary to-accent bg-clip-text text-transparent">
                  {industry}
                </span>
              </CardTitle>
              {industrySummary && (
                <p className="mt-2 text-sm text-muted-foreground">
                  {industrySummary}
                </p>
              )}
            </div>
          </CardHeader>
        </Card>

        {error && (
          <Card className="border-destructive/40 bg-destructive/5">
            <CardContent className="flex items-start gap-3 p-4 text-sm text-destructive">
              <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" />
              <div>{error}</div>
            </CardContent>
          </Card>
        )}

        {clarifyQuestion && (
          <ClarificationCard
            question={clarifyQuestion}
            onAnswer={onAnswer}
          />
        )}

        {companies.length > 0 && (
          <section>
            <h2 className="mb-3 flex items-center gap-2 text-sm font-semibold uppercase tracking-wider text-muted-foreground">
              <LineChart className="h-4 w-4" />
              Candidate companies
              <Badge variant="muted" className="ml-1">
                {companies.length}
              </Badge>
            </h2>
            <div className="grid gap-4 sm:grid-cols-2">
              {companies.map((c) => (
                <CompanyCard
                  key={c.ticker}
                  company={c}
                  snapshot={stocks[c.ticker]}
                />
              ))}
            </div>
          </section>
        )}

        {recommendation && (
          <section>
            <h2 className="mb-3 flex items-center gap-2 text-sm font-semibold uppercase tracking-wider text-muted-foreground">
              <Sparkles className="h-4 w-4" />
              Recommendation
            </h2>
            <RecommendationPanel
              summary={recommendation.summary}
              picks={recommendation.picks}
            />
          </section>
        )}
      </div>

      {/* Side rail */}
      <aside className="lg:sticky lg:top-6 lg:self-start">
        <Card className="border-border/40 bg-card/40 backdrop-blur-xl">
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Brain className="h-4 w-4 text-primary" />
              Agent activity
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="max-h-[60vh] overflow-y-auto pr-1 scrollbar-thin">
              <AgentTimeline steps={steps} loading={loading} />
            </div>
            {!loading && steps.length === 0 && (
              <p className="text-sm text-muted-foreground">
                Waiting for the first agent response…
              </p>
            )}
          </CardContent>
        </Card>
        <a
          href="https://github.com/anthropics/claude-code"
          target="_blank"
          rel="noreferrer"
          className="mt-4 inline-flex items-center gap-1 text-xs text-muted-foreground hover:text-foreground"
        >
          Read the architecture
          <ArrowUpRight className="h-3 w-3" />
        </a>
      </aside>
    </div>
  );
}
