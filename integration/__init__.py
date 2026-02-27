"""
StepGen Integration Module
========================

Translator layer between stepgen_ui (Streamlit dashboard) and design_model (physics engine).

This module handles:
- Configuration format conversion (UI dict ↔ DeviceConfig)
- Unit conversions (μm/mL/hr/mbar ↔ SI units)
- Physics engine API wrapping with graceful fallback
- Result caching and performance optimization
- Error handling and user feedback

Usage:
    from integration import convert_ui_to_device_config, run_simulation_safe

    # Convert UI form data to physics engine format
    device_config = convert_ui_to_device_config(ui_dict)

    # Run simulation with graceful fallback
    results = run_simulation_safe(device_config, Po_mbar=200, Qw_mlhr=5)
"""

from .config_converter import (
    ui_dict_to_device_config,
    device_config_to_ui_dict,
    validate_ui_config,
)

from .unit_conversion import (
    convert_ui_to_si,
    convert_si_to_ui,
    UnitConverter,
    um_to_m, m_to_um,
    mbar_to_pa, pa_to_mbar,
    mlhr_to_m3s, m3s_to_mlhr,
)

from .physics_wrapper import (
    run_simulation_safe,
    run_sweep_safe,
    check_physics_engine_available,
    get_integration_status,
    PHYSICS_ENGINE_AVAILABLE,
)

from .cache_manager import (
    cache_simulation_result,
    get_cached_result,
    clear_cache,
    get_cache_stats,
)

__version__ = "0.1.0"
__all__ = [
    # Config conversion
    "ui_dict_to_device_config",
    "device_config_to_ui_dict",
    "validate_ui_config",
    # Unit conversion
    "convert_ui_to_si",
    "convert_si_to_ui",
    "UnitConverter",
    "um_to_m", "m_to_um",
    "mbar_to_pa", "pa_to_mbar",
    "mlhr_to_m3s", "m3s_to_mlhr",
    # Physics integration
    "run_simulation_safe",
    "run_sweep_safe",
    "check_physics_engine_available",
    "get_integration_status",
    "PHYSICS_ENGINE_AVAILABLE",
    # Caching
    "cache_simulation_result",
    "get_cached_result",
    "clear_cache",
    "get_cache_stats",
]