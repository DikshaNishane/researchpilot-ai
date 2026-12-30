import React from "react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MotionConfig } from "framer-motion";
import { MemoryRouter } from "react-router-dom";
import { describe, expect, it, vi } from "vitest";
import { AuthProvider } from "@/context/AuthContext";
import { ProjectProvider } from "@/context/ProjectContext";
import { LoginPage } from "@/pages/AuthPages";
import { LandingPage } from "@/pages/LandingPage";

vi.mock("@/lib/api", () => ({
  api: {
    get: vi.fn().mockResolvedValue({ data: [] }),
    post: vi.fn().mockRejectedValue(new Error("Invalid credentials")),
  },
  getApiErrorMessage: (err: Error) => err.message,
}));

function wrap(ui: React.ReactElement) {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <MotionConfig reducedMotion="always">
      <QueryClientProvider client={qc}>
        <AuthProvider>
          <ProjectProvider>
            <MemoryRouter>{ui}</MemoryRouter>
          </ProjectProvider>
        </AuthProvider>
      </QueryClientProvider>
    </MotionConfig>
  );
}

describe("ResearchPilot AI Frontend", () => {
  it("renders landing page with top nav, interactive walkthrough player, and illustrative label", () => {
    wrap(<LandingPage />);
    expect(screen.getAllByText(/ResearchPilot/i).length).toBeGreaterThan(0);
    expect(screen.getByText(/Evidence-Grounded Literature Reviews/i)).toBeInTheDocument();
    expect(screen.getByText(/ILLUSTRATIVE WALKTHROUGH/i)).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /Pause walkthrough/i })).toBeInTheDocument();
  });

  it("validates login form inputs and shows errors", async () => {
    wrap(<LoginPage />);
    fireEvent.change(screen.getByPlaceholderText("you@university.edu"), { target: { value: "not-an-email" } });
    fireEvent.click(screen.getByRole("button", { name: /Sign in/i }));
    await waitFor(() => {
      expect(screen.getByText(/Enter a valid email address/i)).toBeInTheDocument();
    });
  });

  it("switches walkthrough video chapters cleanly", async () => {
    wrap(<LandingPage />);
    fireEvent.click(screen.getByRole("button", { name: /02 · Multi-Source Search/i }));
    expect(await screen.findByText(/OpenAlex, Crossref, arXiv & PDF Ingestion/i)).toBeInTheDocument();
  });
});
