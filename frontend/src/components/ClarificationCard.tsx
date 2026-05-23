import { useState } from "react";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { HelpCircle, Send } from "lucide-react";

const SUGGESTIONS = [
  "3 months, conservative",
  "1 year, moderate",
  "5 years, aggressive",
];

export function ClarificationCard({
  question,
  onAnswer,
}: {
  question: string;
  onAnswer: (text: string) => void;
}) {
  const [text, setText] = useState("");

  const submit = (value: string) => {
    const t = value.trim();
    if (!t) return;
    onAnswer(t);
    setText("");
  };

  return (
    <Card className="border-accent/40 bg-accent/5 shadow-lg shadow-accent/10">
      <CardHeader className="flex flex-row items-start gap-3 space-y-0">
        <div className="flex h-9 w-9 items-center justify-center rounded-full bg-accent/15 text-accent">
          <HelpCircle className="h-5 w-5" />
        </div>
        <div className="space-y-1">
          <CardTitle className="text-accent">The agent needs your input</CardTitle>
          <p className="text-sm text-muted-foreground">{question}</p>
        </div>
      </CardHeader>
      <CardContent className="space-y-3">
        <form
          className="flex gap-2"
          onSubmit={(e) => {
            e.preventDefault();
            submit(text);
          }}
        >
          <Input
            value={text}
            onChange={(e) => setText(e.target.value)}
            placeholder="e.g. 1 year horizon, moderate risk"
            autoFocus
          />
          <Button type="submit" variant="gradient">
            <Send className="h-4 w-4" />
            Send
          </Button>
        </form>
        <div className="flex flex-wrap gap-2">
          {SUGGESTIONS.map((s) => (
            <button
              key={s}
              onClick={() => submit(s)}
              className="rounded-full border border-border/60 bg-background/40 px-3 py-1 text-xs text-muted-foreground transition hover:border-accent/50 hover:text-accent"
            >
              {s}
            </button>
          ))}
        </div>
      </CardContent>
    </Card>
  );
}
