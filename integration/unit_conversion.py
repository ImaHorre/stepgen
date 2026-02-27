"""
Unit Conversion Utilities
========================

Handles conversion between UI-friendly units and SI units used by the physics engine.

UI Units (User-Friendly):
- Length: μm (micrometers)
- Pressure: mbar (millibar)
- Flow Rate: mL/hr (milliliters per hour)
- Frequency: Hz (hertz)
- Viscosity: Pa·s (pascal-seconds)
- Surface Tension: N/m (newtons per meter)

SI Units (Physics Engine):
- Length: m (meters)
- Pressure: Pa (pascals)
- Flow Rate: m³/s (cubic meters per second)
- Frequency: Hz (hertz) - same
- Viscosity: Pa·s (pascal-seconds) - same
- Surface Tension: N/m (newtons per meter) - same
"""

from typing import Dict, Any, Union
import logging

logger = logging.getLogger(__name__)


class UnitConverter:
    """Centralized unit conversion with validation and error handling."""

    # Conversion factors from UI units to SI units
    _UI_TO_SI = {
        # Length conversions
        'length_um_to_m': 1e-6,
        'length_mm_to_m': 1e-3,

        # Pressure conversions
        'pressure_mbar_to_pa': 100.0,

        # Flow rate conversions
        'flow_mlhr_to_m3s': (1e-6) / 3600.0,  # mL/hr → m³/s

        # Area conversions
        'area_mm2_to_m2': 1e-6,
        'area_cm2_to_m2': 1e-4,

        # Volume conversions
        'volume_ml_to_m3': 1e-6,
    }

    # SI to UI conversion factors (inverse of above)
    _SI_TO_UI = {
        'length_m_to_um': 1e6,
        'length_m_to_mm': 1e3,
        'pressure_pa_to_mbar': 1.0 / 100.0,
        'flow_m3s_to_mlhr': 3600.0 / 1e-6,
        'area_m2_to_mm2': 1e6,
        'area_m2_to_cm2': 1e4,
        'volume_m3_to_ml': 1e6,
    }

    @classmethod
    def ui_to_si(cls, value: float, conversion_type: str) -> float:
        """Convert from UI units to SI units."""
        if conversion_type not in cls._UI_TO_SI:
            raise ValueError(f"Unknown conversion type: {conversion_type}")

        factor = cls._UI_TO_SI[conversion_type]
        result = value * factor

        logger.debug(f"UI→SI: {value} → {result} (factor: {factor}, type: {conversion_type})")
        return result

    @classmethod
    def si_to_ui(cls, value: float, conversion_type: str) -> float:
        """Convert from SI units to UI units."""
        if conversion_type not in cls._SI_TO_UI:
            raise ValueError(f"Unknown conversion type: {conversion_type}")

        factor = cls._SI_TO_UI[conversion_type]
        result = value * factor

        logger.debug(f"SI→UI: {value} → {result} (factor: {factor}, type: {conversion_type})")
        return result

    @classmethod
    def convert_length_dict(cls, length_dict: Dict[str, float], ui_to_si: bool = True) -> Dict[str, float]:
        """Convert a dictionary of length values."""
        conversion_type = 'length_um_to_m' if ui_to_si else 'length_m_to_um'
        convert_func = cls.ui_to_si if ui_to_si else cls.si_to_ui

        return {
            key: convert_func(value, conversion_type)
            for key, value in length_dict.items()
        }

    @classmethod
    def validate_units(cls, value: float, unit_type: str, min_val: float = None, max_val: float = None) -> bool:
        """Validate that a value is within reasonable bounds for its unit type."""

        # Reasonable bounds for different unit types (in UI units)
        bounds = {
            'length_um': (0.1, 10000),      # 0.1 μm to 1 cm
            'pressure_mbar': (0.1, 10000),  # 0.1 to 10000 mbar
            'flow_mlhr': (0.001, 1000),     # 0.001 to 1000 mL/hr
            'viscosity_pas': (1e-6, 1.0),   # 1 μPa·s to 1 Pa·s
        }

        if unit_type in bounds:
            min_bound, max_bound = bounds[unit_type]
            if min_val is not None:
                min_bound = max(min_bound, min_val)
            if max_val is not None:
                max_bound = min(max_bound, max_val)

            is_valid = min_bound <= value <= max_bound
            if not is_valid:
                logger.warning(f"Value {value} outside reasonable bounds [{min_bound}, {max_bound}] for {unit_type}")
            return is_valid

        # If unit type not known, just check for positive values
        return value > 0


# Convenience functions for common conversions
def convert_ui_to_si(value: Union[float, Dict[str, float]], unit_type: str) -> Union[float, Dict[str, float]]:
    """Convert UI units to SI units (convenience function)."""
    if isinstance(value, dict):
        return UnitConverter.convert_length_dict(value, ui_to_si=True)
    return UnitConverter.ui_to_si(value, unit_type)


def convert_si_to_ui(value: Union[float, Dict[str, float]], unit_type: str) -> Union[float, Dict[str, float]]:
    """Convert SI units to UI units (convenience function)."""
    if isinstance(value, dict):
        return UnitConverter.convert_length_dict(value, ui_to_si=False)
    return UnitConverter.si_to_ui(value, unit_type)


# Common conversion shortcuts
def um_to_m(value_um: float) -> float:
    """Convert micrometers to meters."""
    return UnitConverter.ui_to_si(value_um, 'length_um_to_m')


def m_to_um(value_m: float) -> float:
    """Convert meters to micrometers."""
    return UnitConverter.si_to_ui(value_m, 'length_m_to_um')


def mbar_to_pa(value_mbar: float) -> float:
    """Convert millibar to pascals."""
    return UnitConverter.ui_to_si(value_mbar, 'pressure_mbar_to_pa')


def pa_to_mbar(value_pa: float) -> float:
    """Convert pascals to millibar."""
    return UnitConverter.si_to_ui(value_pa, 'pressure_pa_to_mbar')


def mlhr_to_m3s(value_mlhr: float) -> float:
    """Convert mL/hr to m³/s."""
    return UnitConverter.ui_to_si(value_mlhr, 'flow_mlhr_to_m3s')


def m3s_to_mlhr(value_m3s: float) -> float:
    """Convert m³/s to mL/hr."""
    return UnitConverter.si_to_ui(value_m3s, 'flow_m3s_to_mlhr')


if __name__ == "__main__":
    # Basic tests
    print("Unit Conversion Tests:")
    print(f"200 μm → {um_to_m(200)} m")
    print(f"300 mbar → {mbar_to_pa(300)} Pa")
    print(f"5.0 mL/hr → {mlhr_to_m3s(5.0)} m³/s")

    # Round trip test
    original = 500.0
    converted = um_to_m(original)
    back = m_to_um(converted)
    print(f"Round trip: {original} μm → {converted} m → {back} μm")