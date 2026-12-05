(() => {
  "use strict";

  const type = "windows2mqtt-intelligence";
  const tag = "ll-strategy-dashboard-" + type;

  class WindowsEndpointStrategy extends HTMLElement {
    static async generate(config, hass) {
      try {
        const dashboard = await hass.callWS({
          type: "windows2mqtt/dashboard",
        });

        if (
          !dashboard ||
          !Array.isArray(dashboard.views)
        ) {
          throw new Error("Invalid dashboard response");
        }

        return dashboard;
      } catch (_) {
        return {
          title: "Windows Endpoint Intelligence",
          views: [{
            title: "Setup",
            path: "setup",
            cards: [{
              type: "markdown",
              content:
                "## Windows Endpoint Intelligence\n\n" +
                "The dashboard could not be generated. " +
                "Use an administrator account and verify " +
                "that the Windows2MQTT companion is loaded.\n\n" +
                "Existing MQTT monitoring is not modified.",
            }],
          }],
        };
      }
    }
  }

  if (!customElements.get(tag)) {
    customElements.define(tag, WindowsEndpointStrategy);
  }

  window.customStrategies = window.customStrategies || [];

  if (!window.customStrategies.some(
    item => item.type === type
  )) {
    window.customStrategies.push({
      type,
      name: "Windows Endpoint Intelligence",
      description:
        "Read-only Windows endpoint diagnostics",
    });
  }
})();
