import { render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import SpectatorQrCode from "@/components/SpectatorQrCode";
import { buildSpectatorUrl } from "@/lib/spectator-url";

vi.mock("qrcode.react", () => ({
  QRCodeSVG: (props: { value: string }) => (
    <svg data-testid="qr-code-svg" data-value={props.value} />
  ),
}));

describe("SpectatorQrCode", () => {
  it("renders a QR code encoding the same URL buildSpectatorUrl produces for this match", () => {
    const matchId = "11111111-1111-1111-1111-111111111111";
    render(<SpectatorQrCode matchId={matchId} />);

    const svg = screen.getByTestId("qr-code-svg");
    expect(svg.getAttribute("data-value")).toBe(buildSpectatorUrl(matchId));
  });

  it("renders a distinct QR value for a different match id", () => {
    const { unmount } = render(<SpectatorQrCode matchId="aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa" />);
    const valueA = screen.getByTestId("qr-code-svg").getAttribute("data-value");
    unmount();

    render(<SpectatorQrCode matchId="bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb" />);
    const valueB = screen.getByTestId("qr-code-svg").getAttribute("data-value");

    expect(valueA).not.toBe(valueB);
  });
});
