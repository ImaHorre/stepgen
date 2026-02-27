"""
Physics Engine Integration Wrapper
=================================

Safe wrapper around design_model physics engine with graceful fallback to mock data.

This module:
- Detects if design_model is available
- Provides safe functions that fallback to mock data
- Handles errors gracefully with user-friendly messages
- Caches results for performance
- Logs integration activity

Usage:
    from integration.physics_wrapper import run_simulation_safe, PHYSICS_ENGINE_AVAILABLE

    if PHYSICS_ENGINE_AVAILABLE:
        print("Using real physics engine")
    else:
        print("Falling back to mock data")

    # This works regardless of physics engine availability
    results = run_simulation_safe(ui_config, Po_mbar=200, Qw_mlhr=5)
"""

import logging
from typing import Dict, Any, List, Optional, Tuple
import time
from dataclasses import dataclass

from .config_converter import ui_dict_to_device_config, DESIGN_MODEL_AVAILABLE
from .unit_conversion import UnitConverter

logger = logging.getLogger(__name__)

# Try to import physics engine components
try:
    if DESIGN_MODEL_AVAILABLE:
        from stepgen.models.generator import iterative_solve
        from stepgen.models.metrics import compute_metrics
        from stepgen.design.sweep import evaluate_candidate, sweep
        from stepgen.design.operating_map import compute_operating_map
        from stepgen.design.layout import compute_layout
        PHYSICS_ENGINE_AVAILABLE = True
        logger.info("Physics engine successfully imported")
    else:
        raise ImportError("design_model not available")
except ImportError as e:
    logger.warning(f"Physics engine not available: {e}")
    PHYSICS_ENGINE_AVAILABLE = False


@dataclass
class SimulationResult:
    """Standardized simulation result format."""
    success: bool
    data: Dict[str, Any]
    error_message: Optional[str] = None
    computation_time: Optional[float] = None
    used_mock_data: bool = False


def check_physics_engine_available() -> bool:
    """Check if physics engine is available for use."""
    return PHYSICS_ENGINE_AVAILABLE


def generate_mock_simulation_result(ui_config: Dict[str, Any], Po_mbar: float, Qw_mlhr: float) -> Dict[str, Any]:
    """
    Generate realistic mock simulation results based on input parameters.

    Used when physics engine is not available or fails.
    """
    # Extract key parameters for mock calculations
    geometry = ui_config.get('geometry', {})
    main = geometry.get('main', {})
    rung = geometry.get('rung', {})

    Mcl = main.get('Mcl', 10000)  # μm
    pitch = rung.get('pitch', 100)  # μm
    mcw = rung.get('mcw', 20)  # μm
    mcd = rung.get('mcd', 5)  # μm

    # Calculate derived values
    Nmc = int(Mcl // pitch) if pitch > 0 else 100

    # Mock physics calculations (heuristic but realistic)
    # Active fraction based on pressure (sigmoid-like response)
    pressure_factor = min(max((Po_mbar - 100) / 200, 0), 1)  # 0-1 based on 100-300 mbar range
    active_fraction = 0.7 + 0.3 * pressure_factor  # 0.7 to 1.0

    # Flow uniformity (worse at higher pressures due to distribution effects)
    Q_uniformity_pct = 5 + 10 * (1 - pressure_factor)  # 5-15%

    # Window width (better for moderate pressures)
    window_width_mbar = 50 + 50 * (1 - abs(pressure_factor - 0.5) * 2)  # 50-100 mbar

    # Droplet predictions (rough power-law based on exit dimensions)
    exit_width = mcw  # Assume exit = rung width
    exit_depth = mcd  # Assume exit = rung depth
    D_pred_um = 3.4 * (exit_width ** 0.34) * (exit_depth ** 0.72)  # Empirical formula

    # Frequency based on flow rate and droplet size
    droplet_volume_m3 = (4/3) * 3.14159 * ((D_pred_um * 1e-6 / 2) ** 3)
    Q_per_rung_m3s = (Qw_mlhr * 1e-6 / 3600) / Nmc  # Assuming uniform distribution
    f_pred_mean = Q_per_rung_m3s / droplet_volume_m3 if droplet_volume_m3 > 0 else 1.0

    # Peak pressure (rough estimate)
    P_peak_Pa = Po_mbar * 100 * 1.2  # 20% higher than inlet

    return {
        'Nmc': Nmc,
        'Q_oil_total_mlhr': Qw_mlhr * 0.3,  # Assuming 30% oil fraction
        'Q_water_total_mlhr': Qw_mlhr,
        'Q_uniformity_pct': Q_uniformity_pct,
        'dP_uniformity_pct': Q_uniformity_pct * 0.8,  # Pressure uniformity usually better
        'P_peak_Pa': P_peak_Pa,
        'active_fraction': active_fraction,
        'reverse_fraction': max(0, 0.1 - pressure_factor * 0.1),  # Less reverse at higher pressures
        'off_fraction': 1 - active_fraction - max(0, 0.1 - pressure_factor * 0.1),
        'D_pred_um': D_pred_um,
        'f_pred_mean': f_pred_mean,
        'delam_line_load_N_per_m': P_peak_Pa * (main.get('Mcw', 500) * 1e-6),
        'collapse_index': main.get('Mcw', 500) / main.get('Mcd', 100),
        'footprint_area_used_cm2': (main.get('Mcw', 500) * Mcl * 1e-8),  # Rough estimate
        'fits_footprint': True,
        'Po_in_mbar': Po_mbar,
        'Qw_in_mlhr': Qw_mlhr
    }


def run_simulation_safe(ui_config: Dict[str, Any], Po_mbar: float, Qw_mlhr: float,
                       use_cache: bool = True) -> SimulationResult:
    """
    Run simulation with graceful fallback to mock data.

    Args:
        ui_config: UI configuration dictionary
        Po_mbar: Oil inlet pressure [mbar]
        Qw_mlhr: Water inlet flow rate [mL/hr]
        use_cache: Whether to use cached results if available

    Returns:
        SimulationResult with success flag and data
    """
    start_time = time.time()

    try:
        if not PHYSICS_ENGINE_AVAILABLE:
            logger.info("Physics engine not available, using mock data")
            mock_data = generate_mock_simulation_result(ui_config, Po_mbar, Qw_mlhr)
            return SimulationResult(
                success=True,
                data=mock_data,
                computation_time=time.time() - start_time,
                used_mock_data=True
            )

        # Convert UI config to DeviceConfig
        device_config = ui_dict_to_device_config(ui_config)
        if device_config is None:
            raise ValueError("Failed to convert UI config to DeviceConfig")

        # Run physics simulation
        logger.info(f"Running physics simulation: Po={Po_mbar} mbar, Qw={Qw_mlhr} mL/hr")

        # Call iterative solver
        sim_result = iterative_solve(device_config, Po_in_mbar=Po_mbar, Qw_in_mlhr=Qw_mlhr)

        # Compute metrics
        metrics = compute_metrics(device_config, sim_result)

        # Compute layout
        layout = compute_layout(device_config)

        # Combine results into standard format
        result_data = {
            'Nmc': device_config.geometry.Nmc,
            'Q_oil_total_mlhr': UnitConverter.si_to_ui(metrics.Q_oil_total, 'flow_m3s_to_mlhr'),
            'Q_water_total_mlhr': UnitConverter.si_to_ui(metrics.Q_water_total, 'flow_m3s_to_mlhr'),
            'Q_uniformity_pct': metrics.Q_uniformity_pct,
            'dP_uniformity_pct': metrics.dP_uniformity_pct,
            'P_peak_Pa': metrics.P_peak,
            'active_fraction': metrics.active_fraction,
            'reverse_fraction': metrics.reverse_fraction,
            'off_fraction': metrics.off_fraction,
            'D_pred_um': UnitConverter.si_to_ui(metrics.D_pred, 'length_m_to_um'),
            'f_pred_mean': metrics.f_pred_mean,
            'delam_line_load_N_per_m': metrics.delam_line_load,
            'collapse_index': metrics.collapse_index,
            'footprint_area_used_cm2': UnitConverter.si_to_ui(layout.footprint_area_used, 'area_m2_to_cm2'),
            'fits_footprint': layout.fits_footprint,
            'Po_in_mbar': Po_mbar,
            'Qw_in_mlhr': Qw_mlhr
        }

        computation_time = time.time() - start_time
        logger.info(f"Physics simulation completed in {computation_time:.3f}s")

        return SimulationResult(
            success=True,
            data=result_data,
            computation_time=computation_time,
            used_mock_data=False
        )

    except Exception as e:
        error_msg = f"Simulation failed: {e}"
        logger.error(error_msg)

        # Fallback to mock data
        logger.info("Falling back to mock data due to simulation error")
        mock_data = generate_mock_simulation_result(ui_config, Po_mbar, Qw_mlhr)

        return SimulationResult(
            success=False,
            data=mock_data,
            error_message=error_msg,
            computation_time=time.time() - start_time,
            used_mock_data=True
        )


def run_sweep_safe(ui_config: Dict[str, Any], Po_range: List[float], Qw_range: List[float]) -> SimulationResult:
    """
    Run parameter sweep with graceful fallback.

    Args:
        ui_config: Base UI configuration
        Po_range: List of oil pressures to sweep [mbar]
        Qw_range: List of water flow rates to sweep [mL/hr]

    Returns:
        SimulationResult with sweep data
    """
    start_time = time.time()

    try:
        if not PHYSICS_ENGINE_AVAILABLE:
            logger.info("Physics engine not available, generating mock sweep data")

            # Generate mock sweep results
            sweep_data = []
            for Po in Po_range:
                for Qw in Qw_range:
                    point_data = generate_mock_simulation_result(ui_config, Po, Qw)
                    sweep_data.append(point_data)

            return SimulationResult(
                success=True,
                data={'sweep_results': sweep_data, 'total_points': len(sweep_data)},
                computation_time=time.time() - start_time,
                used_mock_data=True
            )

        # Create config variations for each operating point
        base_config = ui_dict_to_device_config(ui_config)
        if base_config is None:
            raise ValueError("Failed to convert UI config to DeviceConfig")

        configs = []
        for Po in Po_range:
            for Qw in Qw_range:
                # Create modified config for this operating point
                from dataclasses import replace
                from stepgen.config import OperatingConfig

                modified_config = replace(
                    base_config,
                    operating=OperatingConfig(
                        Po_in_mbar=Po,
                        Qw_in_mlhr=Qw,
                        P_out_mbar=base_config.operating.P_out_mbar,
                        mode=base_config.operating.mode
                    )
                )
                configs.append(modified_config)

        logger.info(f"Running physics sweep: {len(configs)} configurations")

        # Run sweep using design_model
        sweep_df = sweep(configs)

        # Convert to list of dictionaries for easier handling
        sweep_data = sweep_df.to_dict('records')

        # Convert units back to UI format
        for record in sweep_data:
            if 'Q_oil_total' in record:
                record['Q_oil_total_mlhr'] = UnitConverter.si_to_ui(record['Q_oil_total'], 'flow_m3s_to_mlhr')
            if 'D_pred' in record:
                record['D_pred_um'] = UnitConverter.si_to_ui(record['D_pred'], 'length_m_to_um')

        computation_time = time.time() - start_time
        logger.info(f"Physics sweep completed in {computation_time:.3f}s")

        return SimulationResult(
            success=True,
            data={'sweep_results': sweep_data, 'total_points': len(sweep_data)},
            computation_time=computation_time,
            used_mock_data=False
        )

    except Exception as e:
        error_msg = f"Sweep failed: {e}"
        logger.error(error_msg)

        # Fallback to mock sweep
        logger.info("Falling back to mock sweep data")
        sweep_data = []
        for Po in Po_range:
            for Qw in Qw_range:
                point_data = generate_mock_simulation_result(ui_config, Po, Qw)
                sweep_data.append(point_data)

        return SimulationResult(
            success=False,
            data={'sweep_results': sweep_data, 'total_points': len(sweep_data)},
            error_message=error_msg,
            computation_time=time.time() - start_time,
            used_mock_data=True
        )


def get_integration_status() -> Dict[str, Any]:
    """Get status of physics engine integration."""
    return {
        'design_model_available': DESIGN_MODEL_AVAILABLE,
        'physics_engine_available': PHYSICS_ENGINE_AVAILABLE,
        'integration_version': '0.1.0',
        'fallback_mode': not PHYSICS_ENGINE_AVAILABLE
    }


if __name__ == "__main__":
    # Test physics wrapper
    print("Physics Engine Integration Test")
    print("=" * 40)

    status = get_integration_status()
    for key, value in status.items():
        print(f"{key}: {value}")

    print("\nTesting simulation...")

    test_config = {
        "fluids": {
            "mu_continuous": 0.001,
            "mu_dispersed": 0.03,
        },
        "geometry": {
            "main": {"Mcw": 500, "Mcd": 100, "Mcl": 10000},
            "rung": {"mcw": 20, "mcd": 5, "mcl": 200, "pitch": 100}
        },
        "operating": {
            "Po_in_mbar": 300,
            "Qw_in_mlhr": 5.0
        }
    }

    result = run_simulation_safe(test_config, 300, 5.0)
    print(f"Simulation success: {result.success}")
    print(f"Used mock data: {result.used_mock_data}")
    print(f"Computation time: {result.computation_time:.3f}s")
    if result.error_message:
        print(f"Error: {result.error_message}")

    # Show some key results
    data = result.data
    print(f"\nKey results:")
    print(f"Nmc: {data.get('Nmc', 'N/A')}")
    print(f"Active fraction: {data.get('active_fraction', 'N/A'):.2%}")
    print(f"Predicted diameter: {data.get('D_pred_um', 'N/A'):.1f} μm")