import { describe, expect, it } from "vitest";
import { buildSpectatorUrl } from "@/lib/spectator-url";

describe("buildSpectatorUrl", () => {
  it("builds the spectator URL from the current origin and match id", () => {
    const matchId = "11111111-1111-1111-1111-111111111111";
    expect(buildSpectatorUrl(matchId)).toBe(
      `${window.location.origin}/matches/${matchId}/watch`
    );
  });

  it("produces different URLs for different match ids", () => {
    const urlA = buildSpectatorUrl("aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa");
    const urlB = buildSpectatorUrl("bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb");
    expect(urlA).not.toBe(urlB);
  });
});
