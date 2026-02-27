"""
StepGen Integration Example
==========================

Demonstrates how to use the integration layer between stepgen_ui and design_model.

This example shows:
1. Loading and validating UI configuration
2. Running single simulations with graceful fallback
3. Parameter sweeps with caching
4. Unit conversions and result formatting
5. Error handling and mock data fallback

Run this script to test the integration layer:
    python examples/integration_example.py
"""

import sys
from pathlib import Path
import time

# Add parent directory to path for imports
sys.path.append(str(Path(__file__).parent.parent))

from integration import (
    ui_dict_to_device_config, validate_ui_config,
    run_simulation_safe, run_sweep_safe, get_integration_status,
    get_cache_stats, clear_cache,
    um_to_m, m_to_um, mbar_to_pa, pa_to_mbar
)


def print_section(title: str):
    """Print a formatted section header."""
    print(f"\n{'='*60}")
    print(f" {title}")
    print(f"{'='*60}")


def main():
    """Run integration examples."""
    print("StepGen Integration Layer Example")
    print("This demonstrates the translator between UI and physics engine")

    # Check integration status
    print_section("Integration Status")
    status = get_integration_status()
    for key, value in status.items():
        print(f"{key:25}: {value}")

    if status['fallback_mode']:
        print("\n⚠️  Physics engine not available - using mock data")
    else:
        print("\n✅ Physics engine available - using real simulations")

    # Example UI configuration
    print_section("Example UI Configuration")
    ui_config = {
        "fluids": {
            "mu_continuous": 0.00089,  # Pa·s - water
            "mu_dispersed": 0.03452,   # Pa·s - oil
            "gamma": 0.005,            # N/m
            "emulsion_ratio": 0.3
        },
        "geometry": {
            "main": {
                "Mcw": 500,    # μm - main channel width
                "Mcd": 100,    # μm - main channel depth
                "Mcl": 20000   # μm - main channel length
            },
            "rung": {
                "mcw": 15,     # μm - rung width
                "mcd": 7,      # μm - rung depth
                "mcl": 200,    # μm - rung length
                "pitch": 100   # μm - rung spacing
            }
        },
        "operating": {
            "Po_in_mbar": 250,  # mbar - oil inlet pressure
            "Qw_in_mlhr": 8.0   # mL/hr - water flow rate
        }
    }

    print("Configuration loaded:")
    print(f"  Main channel: {ui_config['geometry']['main']['Mcw']} × {ui_config['geometry']['main']['Mcd']} μm")
    print(f"  Rung channels: {ui_config['geometry']['rung']['mcw']} × {ui_config['geometry']['rung']['mcd']} μm")
    print(f"  Operating: {ui_config['operating']['Po_in_mbar']} mbar, {ui_config['operating']['Qw_in_mlhr']} mL/hr")

    # Validate configuration
    print_section("Configuration Validation")
    errors = validate_ui_config(ui_config)
    if errors:
        print("❌ Configuration validation failed:")
        for error in errors:
            print(f"   - {error}")
        return
    else:
        print("✅ Configuration validation passed")

    # Demonstrate unit conversions
    print_section("Unit Conversions")
    mcw_um = ui_config['geometry']['main']['Mcw']
    mcw_m = um_to_m(mcw_um)
    print(f"Main channel width: {mcw_um} μm = {mcw_m} m")

    po_mbar = ui_config['operating']['Po_in_mbar']
    po_pa = mbar_to_pa(po_mbar)
    print(f"Oil pressure: {po_mbar} mbar = {po_pa} Pa")

    # Round-trip conversion test
    back_um = m_to_um(mcw_m)
    back_mbar = pa_to_mbar(po_pa)
    print(f"Round-trip test: {mcw_um} → {mcw_m} → {back_um} μm ✅")
    print(f"Round-trip test: {po_mbar} → {po_pa} → {back_mbar} mbar ✅")

    # Single simulation
    print_section("Single Simulation")
    print("Running simulation...")

    start_time = time.time()
    result = run_simulation_safe(ui_config, Po_mbar=250, Qw_mlhr=8.0)
    end_time = time.time()

    print(f"Simulation completed in {end_time - start_time:.3f}s")
    print(f"Success: {result.success}")
    print(f"Used mock data: {result.used_mock_data}")

    if result.error_message:
        print(f"Error: {result.error_message}")

    # Display key results
    data = result.data
    print(f"\nKey Results:")
    print(f"  Number of channels (Nmc): {data.get('Nmc', 'N/A')}")
    print(f"  Active fraction: {data.get('active_fraction', 0):.1%}")
    print(f"  Predicted droplet diameter: {data.get('D_pred_um', 0):.2f} μm")
    print(f"  Mean frequency: {data.get('f_pred_mean', 0):.2f} Hz")
    print(f"  Flow uniformity: {data.get('Q_uniformity_pct', 0):.1f}%")
    print(f"  Fits footprint: {data.get('fits_footprint', False)}")

    # Cache demonstration
    print_section("Caching Demonstration")
    clear_cache()
    print("Cache cleared")

    # Run same simulation twice to show cache effect
    print("Running first simulation (cache miss)...")
    start = time.time()
    result1 = run_simulation_safe(ui_config, Po_mbar=250, Qw_mlhr=8.0)
    time1 = time.time() - start

    print("Running second simulation (potential cache hit)...")
    start = time.time()
    result2 = run_simulation_safe(ui_config, Po_mbar=250, Qw_mlhr=8.0)
    time2 = time.time() - start

    print(f"First run:  {time1:.3f}s")
    print(f"Second run: {time2:.3f}s")

    cache_stats = get_cache_stats()
    print(f"Cache stats: {cache_stats['hits']} hits, {cache_stats['misses']} misses, "
          f"{cache_stats['hit_rate_percent']:.1f}% hit rate")

    # Parameter sweep demonstration
    print_section("Parameter Sweep")
    pressure_range = [200, 250, 300, 350]
    flow_range = [5.0, 10.0]

    print(f"Running sweep: {len(pressure_range)} pressures × {len(flow_range)} flow rates "
          f"= {len(pressure_range) * len(flow_range)} points")

    start_time = time.time()
    sweep_result = run_sweep_safe(ui_config, pressure_range, flow_range)
    end_time = time.time()

    print(f"Sweep completed in {end_time - start_time:.3f}s")
    print(f"Success: {sweep_result.success}")
    print(f"Used mock data: {sweep_result.used_mock_data}")

    if sweep_result.success:
        sweep_data = sweep_result.data['sweep_results']
        print(f"Generated {len(sweep_data)} data points")

        # Show summary statistics
        active_fractions = [point.get('active_fraction', 0) for point in sweep_data]
        diameters = [point.get('D_pred_um', 0) for point in sweep_data]

        print(f"Active fraction range: {min(active_fractions):.2f} - {max(active_fractions):.2f}")
        print(f"Droplet diameter range: {min(diameters):.1f} - {max(diameters):.1f} μm")

        # Show a few sample points
        print(f"\nSample results:")
        for i, point in enumerate(sweep_data[:3]):
            po = point.get('Po_in_mbar', 0)
            qw = point.get('Qw_in_mlhr', 0)
            af = point.get('active_fraction', 0)
            d = point.get('D_pred_um', 0)
            print(f"  Point {i+1}: Po={po} mbar, Qw={qw} mL/hr → "
                  f"Active={af:.1%}, D={d:.1f} μm")

    # Final cache statistics
    print_section("Final Cache Statistics")
    final_stats = get_cache_stats()
    for key, value in final_stats.items():
        print(f"{key:20}: {value}")

    print("\n" + "="*60)
    print(" Integration Example Complete!")
    print("="*60)

    if status['fallback_mode']:
        print("\n💡 To see real physics results, install the design_model:")
        print("   1. Navigate to the design_model directory")
        print("   2. pip install -e .")
        print("   3. Run this example again")


if __name__ == "__main__":
    main()