import { describe, expect, it } from "vitest";
import { render, screen } from "@testing-library/react";

import { ThemeProvider } from "@/components/ThemeProvider";
import { Navbar } from "@/components/Navbar";
import { Sidebar } from "@/components/Sidebar";
import { NAV_ITEMS } from "@/lib/constants";

describe("App shell pieces", () => {
  it("ThemeProvider mounts children into the DOM", () => {
    render(
      <ThemeProvider>
        <p data-testid="child">thunder struck</p>
      </ThemeProvider>,
    );
    expect(screen.getByTestId("child")).toHaveTextContent("thunder struck");
    expect(document.documentElement.getAttribute("data-theme")).toBe("dark");
  });

  it("Navbar renders every navigation item", () => {
    render(<Navbar />);
    for (const item of NAV_ITEMS) {
      expect(screen.getByText(item.label)).toBeInTheDocument();
    }
  });

  it("Sidebar exposes hash-based links and a status card", () => {
    render(<Sidebar />);
    expect(screen.getByText("Overview")).toBeInTheDocument();
    expect(screen.getByText("API online")).toBeInTheDocument();
    expect(screen.getByText("Automation armed")).toBeInTheDocument();
  });
});
