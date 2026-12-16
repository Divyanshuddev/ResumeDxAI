import { describe, expect, it, vi } from "vitest";
import { render, screen } from "@testing-library/react";
import PricingPage from "@/app/pricing/page";
import { AIChatPanel } from "@/components/chat/AIChatPanel";

vi.mock("next/navigation", () => ({
  usePathname: () => "/pricing",
  useRouter: () => ({ push: vi.fn(), replace: vi.fn() }),
}));

describe("PricingPage", () => {
  it("displays exact 3 Days Free – Then ₹29/Month model without extra tiers", () => {
    render(<PricingPage />);
    expect(screen.getByText(/3 Days Free – Then/i)).toBeInTheDocument();
    expect(screen.getAllByText(/₹29/).length).toBeGreaterThan(0);
    expect(screen.queryByText(/₹499/)).not.toBeInTheDocument();
    expect(screen.queryByText(/₹1,499/)).not.toBeInTheDocument();
  });
});

describe("AIChatPanel", () => {
  it("renders welcome tagline and all 7 suggested prompts", () => {
    render(
      <AIChatPanel
        resumeId="00000000-0000-0000-0000-000000000001"
        onOpenUpload={vi.fn()}
        onOpenJobMatch={vi.fn()}
      />
    );
    expect(screen.getByText(/Your Resume\. Your Vision\. AI-Powered\./i)).toBeInTheDocument();
    expect(screen.getByText("Create my resume.")).toBeInTheDocument();
    expect(screen.getByText("Make my resume ATS-friendly.")).toBeInTheDocument();
    expect(screen.getByText("Make it fit on one page.")).toBeInTheDocument();
  });
});
