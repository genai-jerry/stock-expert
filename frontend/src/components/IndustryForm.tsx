import { useState } from "react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Search, Sparkles } from "lucide-react";

const QUICK_PICKS = [
  "Artificial Intelligence",
  "Semiconductor",
  "Electric Vehicles",
  "Pharma",
  "Energy",
  "Banking",
];

export function IndustryForm({
  onSubmit,
  disabled,
}: {
  onSubmit: (industry: string) => void;
  disabled?: boolean;
}) {
  const [industry, setIndustry] = useState("");

  const submit = (value: string) => {
    const v = value.trim();
    if (!v || disabled) return;
    onSubmit(v);
  };

  return (
    <div className="space-y-4">
      <form
        className="flex flex-col gap-2 sm:flex-row"
        onSubmit={(e) => {
          e.preventDefault();
          submit(industry);
        }}
      >
        <div className="relative flex-1">
          <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground" />
          <Input
            value={industry}
            onChange={(e) => setIndustry(e.target.value)}
            placeholder="Which industry interests you? e.g. Semiconductor, Pharma, EV…"
            className="pl-9"
            disabled={disabled}
          />
        </div>
        <Button
          type="submit"
          variant="gradient"
          size="lg"
          disabled={disabled || !industry.trim()}
        >
          <Sparkles className="h-4 w-4" />
          Research
        </Button>
      </form>
      <div className="flex flex-wrap gap-2">
        {QUICK_PICKS.map((p) => (
          <button
            key={p}
            type="button"
            disabled={disabled}
            onClick={() => {
              setIndustry(p);
              submit(p);
            }}
            className="rounded-full border border-border/60 bg-background/40 px-3 py-1 text-xs text-muted-foreground transition hover:border-primary/50 hover:text-primary disabled:opacity-40"
          >
            {p}
          </button>
        ))}
      </div>
    </div>
  );
}
