import React from "react";
import { AlertTriangle, RotateCcw } from "lucide-react";
import { Button, Card } from "@/components/ui/primitives";

interface State {
  hasError: boolean;
  message: string;
}

export class ErrorBoundary extends React.Component<{ children: React.ReactNode }, State> {
  state: State = { hasError: false, message: "" };

  static getDerivedStateFromError(error: Error): State {
    return { hasError: true, message: error?.message || "Unexpected rendering error." };
  }

  componentDidCatch(_error: Error) {
    // Keep error handling self-contained without exposing sensitive details
  }

  render() {
    if (this.state.hasError) {
      return (
        <div className="flex min-h-[60vh] items-center justify-center p-6">
          <Card className="max-w-md p-6 text-center space-y-4">
            <div className="mx-auto flex h-12 w-12 items-center justify-center rounded-2xl border border-rose-400/40 bg-rose-500/15 text-rose-300">
              <AlertTriangle className="h-6 w-6" />
            </div>
            <h2 className="text-lg font-bold text-white">Something went wrong on this page</h2>
            <p className="text-xs text-slate-300">{this.state.message}</p>
            <Button
              size="sm"
              onClick={() => {
                this.setState({ hasError: false, message: "" });
                window.location.href = "/dashboard";
              }}
            >
              <RotateCcw className="h-3.5 w-3.5" /> Return to Dashboard
            </Button>
          </Card>
        </div>
      );
    }
    return this.props.children;
  }
}
