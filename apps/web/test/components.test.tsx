import { describe, expect, it, vi } from "vitest";
import { fireEvent, render, screen } from "@testing-library/react";

import { Button } from "@/components/Button";
import { Badge, PriorityBadge, StatusBadge } from "@/components/Badge";
import { Avatar } from "@/components/Avatar";
import { Card, CardContent, CardHeader } from "@/components/Card";
import { Input } from "@/components/Input";
import { Modal } from "@/components/Modal";

describe("Button", () => {
  it("renders the label and handles clicks", () => {
    const onClick = vi.fn();
    render(<Button onClick={onClick}>Shock me</Button>);
    fireEvent.click(screen.getByRole("button", { name: "Shock me" }));
    expect(onClick).toHaveBeenCalledTimes(1);
  });

  it("disables interaction while loading", () => {
    const onClick = vi.fn();
    render(<Button loading onClick={onClick}>Save</Button>);
    const button = screen.getByRole("button");
    expect(button).toBeDisabled();
    fireEvent.click(button);
    expect(onClick).not.toHaveBeenCalled();
  });

  it("applies variant and size classes", () => {
    render(<Button variant="danger" size="lg">Delete</Button>);
    expect(screen.getByRole("button").className).toContain("btn--danger");
    expect(screen.getByRole("button").className).toContain("btn--lg");
  });
});

describe("Badge", () => {
  it("maps project status to a tone", () => {
    render(<StatusBadge status="active" />);
    const badge = screen.getByText("Active");
    expect(badge.className).toContain("badge--info");
  });

  it("maps priority to a tone", () => {
    render(<PriorityBadge priority="critical" />);
    expect(screen.getByText("Critical").className).toContain("badge--danger");
  });

  it("falls back to title case for unknown statuses", () => {
    render(<Badge>custom</Badge>);
    expect(screen.getByText("custom")).toBeInTheDocument();
  });
});

describe("Avatar", () => {
  it("shows initials derived from the name", () => {
    render(<Avatar name="Ada Storm" />);
    expect(screen.getByText("AS")).toBeInTheDocument();
  });

  it("falls back to the bolt glyph for empty names", () => {
    render(<Avatar name="" />);
    expect(screen.getByText("⚡")).toBeInTheDocument();
  });
});

describe("Card", () => {
  it("renders header, content and glow class", () => {
    render(
      <Card glow>
        <CardHeader title="Pulse" subtitle="live stats" />
        <CardContent>content body</CardContent>
      </Card>,
    );
    expect(screen.getByText("Pulse")).toBeInTheDocument();
    expect(screen.getByText("live stats")).toBeInTheDocument();
    expect(screen.getByText("content body")).toBeInTheDocument();
    expect(screen.getByText("content body").closest(".card--glow")).not.toBeNull();
  });
});

describe("Input", () => {
  it("shows the error message and marks the input invalid", () => {
    render(<Input label="Email" error="Enter a valid email address" />);
    expect(screen.getByRole("alert")).toHaveTextContent("Enter a valid email address");
    expect(screen.getByRole("textbox")).toHaveAttribute("aria-invalid", "true");
  });
});

describe("Modal", () => {
  it("renders children and closes on ESC", () => {
    const onClose = vi.fn();
    const { unmount } = render(
      <Modal open title="Confirm" onClose={onClose}>
        <p>Are you sure?</p>
      </Modal>,
    );
    expect(screen.getByRole("dialog")).toBeInTheDocument();
    fireEvent.keyDown(window, { key: "Escape" });
    expect(onClose).toHaveBeenCalled();
    unmount();
  });

  it("renders nothing when closed", () => {
    render(
      <Modal open={false} title="Hidden" onClose={() => undefined}>
        <p>Invisible</p>
      </Modal>,
    );
    expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
  });
});
