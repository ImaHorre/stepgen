"""
Configuration Format Converter
==============================

Converts between UI configuration format (nested dictionaries with user-friendly units)
and design_model DeviceConfig format (frozen dataclasses with SI units).

UI Format (stepgen_ui):
    {
        "fluids": {
            "mu_continuous": 0.001,     # Pa·s
            "mu_dispersed": 0.001,      # Pa·s
            "gamma": 0.005              # N/m
        },
        "geometry": {
            "main": {
                "Mcw": 200,             # μm
                "Mcd": 100,             # μm
                "Mcl": 10000            # μm
            },
            "rung": {
                "mcw": 20,              # μm
                "mcd": 50,              # μm
                "mcl": 100,             # μm
                "pitch": 200            # μm
            }
        },
        "operating": {
            "Po_in_mbar": 500,          # mbar
            "Qw_in_mlhr": 5.0           # mL/hr
        }
    }

DeviceConfig Format (design_model):
    DeviceConfig(
        fluids=FluidConfig(mu_continuous=0.001, mu_dispersed=0.001, ...),
        geometry=GeometryConfig(
            main=MainChannelConfig(Mcw=200e-6, Mcd=100e-6, Mcl=10000e-6),
            rung=RungConfig(mcw=20e-6, mcd=50e-6, mcl=100e-6, pitch=200e-6),
            ...
        ),
        operating=OperatingConfig(Po_in_mbar=500, Qw_in_mlhr=5.0),
        ...
    )
"""

import logging
from typing import Dict, Any, Optional, List
from copy import deepcopy

from .unit_conversion import UnitConverter

logger = logging.getLogger(__name__)

# Try to import design_model components with graceful fallback
try:
    from stepgen.config import (
        DeviceConfig, FluidConfig, GeometryConfig, MainChannelConfig,
        RungConfig, JunctionConfig, OperatingConfig, FootprintConfig,
        ManufacturingConfig, DropletModelConfig
    )
    DESIGN_MODEL_AVAILABLE = True
    logger.info("design_model successfully imported")
except ImportError as e:
    logger.warning(f"design_model not available: {e}")
    DESIGN_MODEL_AVAILABLE = False
    # Create mock classes for type hints and testing
    class DeviceConfig: pass
    class FluidConfig: pass
    class GeometryConfig: pass
    class MainChannelConfig: pass
    class RungConfig: pass
    class JunctionConfig: pass
    class OperatingConfig: pass
    class FootprintConfig: pass
    class ManufacturingConfig: pass
    class DropletModelConfig: pass


def validate_ui_config(config: Dict[str, Any]) -> List[str]:
    """
    Validate UI configuration format and return list of errors.

    Args:
        config: UI configuration dictionary

    Returns:
        List of error messages (empty if valid)
    """
    errors = []

    # Check top-level required sections
    required_sections = ['fluids', 'geometry', 'operating']
    for section in required_sections:
        if section not in config:
            errors.append(f"Missing required section: {section}")
            continue

        if not isinstance(config[section], dict):
            errors.append(f"Section {section} must be a dictionary")

    if errors:  # Don't continue validation if major structure is wrong
        return errors

    # Validate fluids section
    fluids = config['fluids']
    required_fluid_keys = ['mu_continuous', 'mu_dispersed']
    for key in required_fluid_keys:
        if key not in fluids:
            errors.append(f"Missing fluid parameter: {key}")
        elif not isinstance(fluids[key], (int, float)) or fluids[key] <= 0:
            errors.append(f"Fluid parameter {key} must be a positive number")

    # Validate geometry section
    geometry = config['geometry']
    if 'main' not in geometry or 'rung' not in geometry:
        errors.append("Geometry section must contain 'main' and 'rung' subsections")
        return errors  # Can't continue without these

    # Validate main channel geometry
    main = geometry['main']
    required_main_keys = ['Mcw', 'Mcd', 'Mcl']
    for key in required_main_keys:
        if key not in main:
            errors.append(f"Missing main channel parameter: {key}")
        elif not isinstance(main[key], (int, float)) or main[key] <= 0:
            errors.append(f"Main channel parameter {key} must be a positive number")

    # Validate rung geometry
    rung = geometry['rung']
    required_rung_keys = ['mcw', 'mcd', 'mcl', 'pitch']
    for key in required_rung_keys:
        if key not in rung:
            errors.append(f"Missing rung parameter: {key}")
        elif not isinstance(rung[key], (int, float)) or rung[key] <= 0:
            errors.append(f"Rung parameter {key} must be a positive number")

    # Validate operating conditions
    operating = config['operating']
    required_operating_keys = ['Po_in_mbar', 'Qw_in_mlhr']
    for key in required_operating_keys:
        if key not in operating:
            errors.append(f"Missing operating parameter: {key}")
        elif not isinstance(operating[key], (int, float)) or operating[key] <= 0:
            errors.append(f"Operating parameter {key} must be a positive number")

    # Physical reasonableness checks
    if 'main' in geometry and 'rung' in geometry:
        main_geom = geometry['main']
        rung_geom = geometry['rung']

        # Main channel should be larger than rungs
        if all(k in main_geom for k in ['Mcw', 'Mcd']) and all(k in rung_geom for k in ['mcw', 'mcd']):
            if main_geom['Mcw'] < rung_geom['mcw']:
                errors.append("Main channel width should be larger than rung width")
            if main_geom['Mcd'] < rung_geom['mcd']:
                errors.append("Main channel depth should be larger than rung depth")

        # Pitch should be larger than rung width to avoid overlap
        if 'pitch' in rung_geom and 'mcw' in rung_geom:
            if rung_geom['pitch'] <= rung_geom['mcw']:
                errors.append("Rung pitch should be larger than rung width")

    return errors


def ui_dict_to_device_config(config: Dict[str, Any], strict_validation: bool = True) -> Optional[DeviceConfig]:
    """
    Convert UI configuration dictionary to design_model DeviceConfig.

    Args:
        config: UI configuration dictionary
        strict_validation: If True, raise exception on validation errors

    Returns:
        DeviceConfig object, or None if conversion fails and strict_validation=False

    Raises:
        ValueError: If config validation fails and strict_validation=True
        ImportError: If design_model is not available
    """
    if not DESIGN_MODEL_AVAILABLE:
        raise ImportError("design_model not available - cannot create DeviceConfig")

    # Validate configuration
    errors = validate_ui_config(config)
    if errors:
        error_msg = f"Configuration validation failed: {'; '.join(errors)}"
        logger.error(error_msg)
        if strict_validation:
            raise ValueError(error_msg)
        return None

    try:
        # Convert fluids section
        fluids_dict = config['fluids']
        fluids = FluidConfig(
            mu_continuous=float(fluids_dict['mu_continuous']),
            mu_dispersed=float(fluids_dict['mu_dispersed']),
            emulsion_ratio=float(fluids_dict.get('emulsion_ratio', 0.3)),
            gamma=float(fluids_dict.get('gamma', 0.005)),
            temperature_C=float(fluids_dict.get('temperature_C', 25.0))
        )

        # Convert geometry section
        geometry_dict = config['geometry']

        # Main channel (convert μm to m)
        main_dict = geometry_dict['main']
        main = MainChannelConfig(
            Mcd=UnitConverter.ui_to_si(float(main_dict['Mcd']), 'length_um_to_m'),
            Mcw=UnitConverter.ui_to_si(float(main_dict['Mcw']), 'length_um_to_m'),
            Mcl=UnitConverter.ui_to_si(float(main_dict['Mcl']), 'length_um_to_m')
        )

        # Rung channels (convert μm to m)
        rung_dict = geometry_dict['rung']
        rung = RungConfig(
            mcd=UnitConverter.ui_to_si(float(rung_dict['mcd']), 'length_um_to_m'),
            mcw=UnitConverter.ui_to_si(float(rung_dict['mcw']), 'length_um_to_m'),
            mcl=UnitConverter.ui_to_si(float(rung_dict['mcl']), 'length_um_to_m'),
            pitch=UnitConverter.ui_to_si(float(rung_dict['pitch']), 'length_um_to_m'),
            constriction_ratio=float(rung_dict.get('constriction_ratio', 1.0))
        )

        # Junction (default to rung dimensions if not specified)
        junction_dict = geometry_dict.get('junction', {})
        junction = JunctionConfig(
            exit_width=UnitConverter.ui_to_si(
                float(junction_dict.get('exit_width', rung_dict['mcw'])), 'length_um_to_m'
            ),
            exit_depth=UnitConverter.ui_to_si(
                float(junction_dict.get('exit_depth', rung_dict['mcd'])), 'length_um_to_m'
            ),
            junction_type=str(junction_dict.get('junction_type', 'step'))
        )

        geometry = GeometryConfig(main=main, rung=rung, junction=junction)

        # Convert operating section (mbar and mL/hr stay as-is, they're native to design_model)
        operating_dict = config['operating']
        operating = OperatingConfig(
            Po_in_mbar=float(operating_dict['Po_in_mbar']),
            Qw_in_mlhr=float(operating_dict['Qw_in_mlhr']),
            P_out_mbar=float(operating_dict.get('P_out_mbar', 0.0)),
            mode=str(operating_dict.get('mode', 'A'))
        )

        # Optional sections with defaults
        footprint_dict = config.get('footprint', {})
        footprint = FootprintConfig(
            footprint_area_cm2=float(footprint_dict.get('footprint_area_cm2', 10.0)),
            footprint_aspect_ratio=float(footprint_dict.get('footprint_aspect_ratio', 1.5)),
            lane_spacing=UnitConverter.ui_to_si(
                float(footprint_dict.get('lane_spacing_um', 500)), 'length_um_to_m'
            ),
            turn_radius=UnitConverter.ui_to_si(
                float(footprint_dict.get('turn_radius_um', 500)), 'length_um_to_m'
            ),
            reserve_border=UnitConverter.ui_to_si(
                float(footprint_dict.get('reserve_border_mm', 2)), 'length_mm_to_m'
            )
        )

        manufacturing_dict = config.get('manufacturing', {})
        manufacturing = ManufacturingConfig(
            max_main_depth=UnitConverter.ui_to_si(
                float(manufacturing_dict.get('max_main_depth_um', 200)), 'length_um_to_m'
            ),
            min_feature_width=UnitConverter.ui_to_si(
                float(manufacturing_dict.get('min_feature_width_um', 0.5)), 'length_um_to_m'
            ),
            max_main_width=UnitConverter.ui_to_si(
                float(manufacturing_dict.get('max_main_width_um', 1000)), 'length_um_to_m'
            )
        )

        droplet_dict = config.get('droplet_model', {})
        droplet_model = DropletModelConfig(
            k=float(droplet_dict.get('k', 3.3935)),
            a=float(droplet_dict.get('a', 0.3390)),
            b=float(droplet_dict.get('b', 0.7198)),
            dP_cap_ow_mbar=float(droplet_dict.get('dP_cap_ow_mbar', 50.0)),
            dP_cap_wo_mbar=float(droplet_dict.get('dP_cap_wo_mbar', 30.0))
        )

        # Create final DeviceConfig
        device_config = DeviceConfig(
            fluids=fluids,
            geometry=geometry,
            operating=operating,
            footprint=footprint,
            manufacturing=manufacturing,
            droplet_model=droplet_model
        )

        logger.info("Successfully converted UI config to DeviceConfig")
        return device_config

    except Exception as e:
        error_msg = f"Failed to convert UI config to DeviceConfig: {e}"
        logger.error(error_msg)
        if strict_validation:
            raise ValueError(error_msg) from e
        return None


def device_config_to_ui_dict(device_config: DeviceConfig) -> Dict[str, Any]:
    """
    Convert design_model DeviceConfig to UI configuration dictionary.

    Args:
        device_config: DeviceConfig object from design_model

    Returns:
        UI configuration dictionary with user-friendly units
    """
    if not DESIGN_MODEL_AVAILABLE:
        raise ImportError("design_model not available - cannot process DeviceConfig")

    try:
        # Convert to UI format with user-friendly units
        ui_config = {
            "fluids": {
                "mu_continuous": device_config.fluids.mu_continuous,
                "mu_dispersed": device_config.fluids.mu_dispersed,
                "emulsion_ratio": device_config.fluids.emulsion_ratio,
                "gamma": device_config.fluids.gamma,
                "temperature_C": device_config.fluids.temperature_C,
            },
            "geometry": {
                "main": {
                    "Mcw": UnitConverter.si_to_ui(device_config.geometry.main.Mcw, 'length_m_to_um'),
                    "Mcd": UnitConverter.si_to_ui(device_config.geometry.main.Mcd, 'length_m_to_um'),
                    "Mcl": UnitConverter.si_to_ui(device_config.geometry.main.Mcl, 'length_m_to_um'),
                },
                "rung": {
                    "mcw": UnitConverter.si_to_ui(device_config.geometry.rung.mcw, 'length_m_to_um'),
                    "mcd": UnitConverter.si_to_ui(device_config.geometry.rung.mcd, 'length_m_to_um'),
                    "mcl": UnitConverter.si_to_ui(device_config.geometry.rung.mcl, 'length_m_to_um'),
                    "pitch": UnitConverter.si_to_ui(device_config.geometry.rung.pitch, 'length_m_to_um'),
                    "constriction_ratio": device_config.geometry.rung.constriction_ratio,
                },
                "junction": {
                    "exit_width": UnitConverter.si_to_ui(device_config.geometry.junction.exit_width, 'length_m_to_um'),
                    "exit_depth": UnitConverter.si_to_ui(device_config.geometry.junction.exit_depth, 'length_m_to_um'),
                    "junction_type": device_config.geometry.junction.junction_type,
                }
            },
            "operating": {
                "Po_in_mbar": device_config.operating.Po_in_mbar,
                "Qw_in_mlhr": device_config.operating.Qw_in_mlhr,
                "P_out_mbar": device_config.operating.P_out_mbar,
                "mode": device_config.operating.mode,
            },
            "footprint": {
                "footprint_area_cm2": device_config.footprint.footprint_area_cm2,
                "footprint_aspect_ratio": device_config.footprint.footprint_aspect_ratio,
                "lane_spacing_um": UnitConverter.si_to_ui(device_config.footprint.lane_spacing, 'length_m_to_um'),
                "turn_radius_um": UnitConverter.si_to_ui(device_config.footprint.turn_radius, 'length_m_to_um'),
                "reserve_border_mm": UnitConverter.si_to_ui(device_config.footprint.reserve_border, 'length_m_to_mm'),
            },
            "manufacturing": {
                "max_main_depth_um": UnitConverter.si_to_ui(device_config.manufacturing.max_main_depth, 'length_m_to_um'),
                "min_feature_width_um": UnitConverter.si_to_ui(device_config.manufacturing.min_feature_width, 'length_m_to_um'),
                "max_main_width_um": UnitConverter.si_to_ui(device_config.manufacturing.max_main_width, 'length_m_to_um'),
            },
            "droplet_model": {
                "k": device_config.droplet_model.k,
                "a": device_config.droplet_model.a,
                "b": device_config.droplet_model.b,
                "dP_cap_ow_mbar": device_config.droplet_model.dP_cap_ow_mbar,
                "dP_cap_wo_mbar": device_config.droplet_model.dP_cap_wo_mbar,
            }
        }

        logger.info("Successfully converted DeviceConfig to UI dict")
        return ui_config

    except Exception as e:
        error_msg = f"Failed to convert DeviceConfig to UI dict: {e}"
        logger.error(error_msg)
        raise ValueError(error_msg) from e


if __name__ == "__main__":
    # Test with mock UI config
    test_ui_config = {
        "fluids": {
            "mu_continuous": 0.001,
            "mu_dispersed": 0.03,
            "gamma": 0.005
        },
        "geometry": {
            "main": {
                "Mcw": 500,
                "Mcd": 100,
                "Mcl": 10000
            },
            "rung": {
                "mcw": 20,
                "mcd": 5,
                "mcl": 200,
                "pitch": 100
            }
        },
        "operating": {
            "Po_in_mbar": 300,
            "Qw_in_mlhr": 5.0
        }
    }

    # Test validation
    errors = validate_ui_config(test_ui_config)
    print(f"Validation errors: {errors}")

    # Test conversion (if design_model available)
    if DESIGN_MODEL_AVAILABLE:
        try:
            device_config = ui_dict_to_device_config(test_ui_config)
            print(f"Conversion successful: {device_config is not None}")
        except Exception as e:
            print(f"Conversion failed: {e}")
    else:
        print("design_model not available - skipping conversion test")