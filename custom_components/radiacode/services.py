"""Response-only spectrum action for loaded Radiacode detectors."""

import voluptuous as vol

from homeassistant.core import (
    HomeAssistant,
    ServiceCall,
    ServiceResponse,
    SupportsResponse,
    callback,
)
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError

from .const import ATTR_ACCUMULATED, CONF_ADDRESS, DOMAIN, SERVICE_GET_SPECTRUM
from .coordinator import RadiaCodeCoordinator


@callback
def async_setup_services(hass: HomeAssistant) -> None:
    """Resolve the detector at call time so entry reloads never leave stale targets."""

    async def _handle_get_spectrum(call: ServiceCall) -> ServiceResponse:
        """Fetch a gamma spectrum on demand and return it as response data."""
        coordinators: dict[str, RadiaCodeCoordinator] = hass.data.get(DOMAIN, {})
        # Platform setup and unload can leave a coordinator in hass.data
        # briefly while its entry is unavailable for actions.
        address = call.data.get(CONF_ADDRESS)
        matches = []
        for entry in hass.config_entries.async_loaded_entries(DOMAIN):
            coordinator = coordinators.get(entry.entry_id)
            if coordinator is not None and (
                address is None or coordinator.address == address.upper()
            ):
                matches.append(coordinator)

        if not matches:
            raise ServiceValidationError("No matching Radiacode device is loaded")
        if len(matches) > 1:
            raise ServiceValidationError(
                "Multiple Radiacode devices configured — "
                "pass 'address' to select one"
            )

        try:
            spectrum = await matches[0].async_get_spectrum(
                accumulated=call.data.get(ATTR_ACCUMULATED, False)
            )
        except Exception as err:
            raise HomeAssistantError(str(err)) from err

        return {
            "duration_s": spectrum.duration_s,
            "channel_count": len(spectrum.counts),
            "total_counts": sum(spectrum.counts),
            "calibration": {
                "a0": spectrum.a0,
                "a1": spectrum.a1,
                "a2": spectrum.a2,
            },
            "truncated": spectrum.truncated,
            "channels": spectrum.counts,
        }

    hass.services.async_register(
        DOMAIN,
        SERVICE_GET_SPECTRUM,
        _handle_get_spectrum,
        schema=vol.Schema(
            {
                vol.Optional(ATTR_ACCUMULATED, default=False): bool,
                vol.Optional(CONF_ADDRESS): str,
            }
        ),
        supports_response=SupportsResponse.ONLY,
    )
