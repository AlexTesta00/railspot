import { flushPromises, mount } from "@vue/test-utils";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { fetchServiceStatus } from "@/api/serviceStatus";
import ServiceStatus from "@/components/ServiceStatus.vue";
import { i18n } from "@/i18n";

vi.mock("@/api/serviceStatus", () => ({ fetchServiceStatus: vi.fn() }));

const fetchServiceStatusMock = vi.mocked(fetchServiceStatus);

function mountComponent() {
  return mount(ServiceStatus, { global: { plugins: [i18n] } });
}

describe("ServiceStatus", () => {
  beforeEach(() => {
    fetchServiceStatusMock.mockReset();
  });

  it("announces the check, then the online status with the version", async () => {
    fetchServiceStatusMock.mockResolvedValue({ kind: "online", version: "0.0.1" });

    const wrapper = mountComponent();
    expect(wrapper.get('[role="status"]').text()).toBe("Verifica della disponibilità in corso…");

    await flushPromises();
    expect(wrapper.get('[role="status"]').text()).toBe("Servizio operativo (versione 0.0.1).");
  });

  it("explains when the service cannot be reached", async () => {
    fetchServiceStatusMock.mockResolvedValue({ kind: "unavailable" });

    const wrapper = mountComponent();
    await flushPromises();

    expect(wrapper.get('[role="status"]').text()).toBe(
      "Servizio non raggiungibile. Riprova più tardi.",
    );
  });
});
