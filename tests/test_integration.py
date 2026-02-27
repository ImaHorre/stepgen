"""
Integration Module Tests
=======================

Test suite for the integration layer between stepgen_ui and design_model.

Tests:
- Unit conversion accuracy and round-trip conversion
- Configuration format conversion and validation
- Physics wrapper functionality with mock fallback
- Cache manager performance and correctness

Run with: python -m pytest tests/test_integration.py -v
"""

import pytest
import json
from typing import Dict, Any

# Import integration modules
import sys
from pathlib import Path
sys.path.append(str(Path(__file__).parent.parent))

from integration.unit_conversion import (
    UnitConverter, um_to_m, m_to_um, mbar_to_pa, pa_to_mbar,
    mlhr_to_m3s, m3s_to_mlhr
)
from integration.config_converter import (
    validate_ui_config, ui_dict_to_device_config, device_config_to_ui_dict,
    DESIGN_MODEL_AVAILABLE
)
from integration.physics_wrapper import (
    run_simulation_safe, get_integration_status, PHYSICS_ENGINE_AVAILABLE
)
from integration.cache_manager import (
    cache_simulation_result, get_cached_result, clear_cache,
    get_cache_stats, _generate_cache_key
)


class TestUnitConversion:
    """Test unit conversion utilities."""

    def test_length_conversions(self):
        """Test length unit conversions."""
        # Micrometers to meters
        assert um_to_m(1000) == 0.001
        assert um_to_m(500) == 0.0005
        assert um_to_m(0) == 0

        # Meters to micrometers
        assert m_to_um(0.001) == 1000
        assert m_to_um(0.0005) == 500
        assert m_to_um(0) == 0

    def test_pressure_conversions(self):
        """Test pressure unit conversions."""
        # Millibar to pascals
        assert mbar_to_pa(1000) == 100000
        assert mbar_to_pa(1) == 100
        assert mbar_to_pa(0) == 0

        # Pascals to millibar
        assert pa_to_mbar(100000) == 1000
        assert pa_to_mbar(100) == 1
        assert pa_to_mbar(0) == 0

    def test_flow_conversions(self):
        """Test flow rate unit conversions."""
        # mL/hr to m³/s
        result = mlhr_to_m3s(3600)  # 3600 mL/hr
        expected = 1e-6  # 1e-6 m³/s
        assert abs(result - expected) < 1e-9

        # m³/s to mL/hr
        result = m3s_to_mlhr(1e-6)  # 1e-6 m³/s
        expected = 3600  # 3600 mL/hr
        assert abs(result - expected) < 1e-3

    def test_round_trip_conversions(self):
        """Test that conversions are reversible."""
        # Length round trip
        original_um = 1234.5
        converted_m = um_to_m(original_um)
        back_um = m_to_um(converted_m)
        assert abs(original_um - back_um) < 1e-9

        # Pressure round trip
        original_mbar = 456.7
        converted_pa = mbar_to_pa(original_mbar)
        back_mbar = pa_to_mbar(converted_pa)
        assert abs(original_mbar - back_mbar) < 1e-9

        # Flow round trip
        original_mlhr = 12.34
        converted_m3s = mlhr_to_m3s(original_mlhr)
        back_mlhr = m3s_to_mlhr(converted_m3s)
        assert abs(original_mlhr - back_mlhr) < 1e-9

    def test_unit_converter_class(self):
        """Test UnitConverter class methods."""
        # UI to SI
        result = UnitConverter.ui_to_si(500, 'length_um_to_m')
        assert result == 0.0005

        # SI to UI
        result = UnitConverter.si_to_ui(0.0005, 'length_m_to_um')
        assert result == 500

        # Invalid conversion type
        with pytest.raises(ValueError):
            UnitConverter.ui_to_si(100, 'invalid_conversion')

    def test_unit_validation(self):
        """Test unit validation."""
        # Valid values
        assert UnitConverter.validate_units(100, 'length_um')  # 100 μm is reasonable
        assert UnitConverter.validate_units(500, 'pressure_mbar')  # 500 mbar is reasonable
        assert UnitConverter.validate_units(5.0, 'flow_mlhr')  # 5 mL/hr is reasonable

        # Invalid values (out of bounds)
        assert not UnitConverter.validate_units(0.01, 'length_um')  # Too small
        assert not UnitConverter.validate_units(50000, 'pressure_mbar')  # Too large


class TestConfigConverter:
    """Test configuration format conversion."""

    @pytest.fixture
    def valid_ui_config(self):
        """Sample valid UI configuration."""
        return {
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

    def test_config_validation_valid(self, valid_ui_config):
        """Test validation of valid configuration."""
        errors = validate_ui_config(valid_ui_config)
        assert len(errors) == 0

    def test_config_validation_missing_sections(self):
        """Test validation with missing sections."""
        incomplete_config = {"fluids": {"mu_continuous": 0.001}}

        errors = validate_ui_config(incomplete_config)
        assert len(errors) > 0
        assert any("Missing required section" in error for error in errors)

    def test_config_validation_invalid_values(self, valid_ui_config):
        """Test validation with invalid values."""
        invalid_config = valid_ui_config.copy()
        invalid_config["fluids"]["mu_continuous"] = -0.001  # Negative value

        errors = validate_ui_config(invalid_config)
        assert len(errors) > 0
        assert any("must be a positive number" in error for error in errors)

    def test_config_validation_physical_reasonableness(self, valid_ui_config):
        """Test physical reasonableness checks."""
        unreasonable_config = valid_ui_config.copy()
        # Make main channel smaller than rung
        unreasonable_config["geometry"]["main"]["Mcw"] = 10  # Smaller than rung mcw=20

        errors = validate_ui_config(unreasonable_config)
        assert len(errors) > 0
        assert any("should be larger than" in error for error in errors)

    @pytest.mark.skipif(not DESIGN_MODEL_AVAILABLE, reason="design_model not available")
    def test_ui_to_device_config_conversion(self, valid_ui_config):
        """Test conversion from UI config to DeviceConfig."""
        device_config = ui_dict_to_device_config(valid_ui_config)

        assert device_config is not None
        assert device_config.fluids.mu_continuous == 0.001
        assert device_config.fluids.mu_dispersed == 0.03

        # Check unit conversion (μm → m)
        assert device_config.geometry.main.Mcw == 500e-6
        assert device_config.geometry.main.Mcd == 100e-6

        # Check operating conditions (mbar and mL/hr stay the same)
        assert device_config.operating.Po_in_mbar == 300
        assert device_config.operating.Qw_in_mlhr == 5.0

    @pytest.mark.skipif(not DESIGN_MODEL_AVAILABLE, reason="design_model not available")
    def test_device_config_to_ui_conversion(self, valid_ui_config):
        """Test round-trip conversion: UI → DeviceConfig → UI."""
        # Convert UI to DeviceConfig
        device_config = ui_dict_to_device_config(valid_ui_config)

        # Convert back to UI format
        ui_config_back = device_config_to_ui_dict(device_config)

        # Check that key values match original
        assert abs(ui_config_back["geometry"]["main"]["Mcw"] - 500) < 1e-9
        assert abs(ui_config_back["geometry"]["main"]["Mcd"] - 100) < 1e-9
        assert abs(ui_config_back["operating"]["Po_in_mbar"] - 300) < 1e-9


class TestPhysicsWrapper:
    """Test physics engine wrapper."""

    @pytest.fixture
    def test_ui_config(self):
        """Test configuration for physics wrapper."""
        return {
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

    def test_integration_status(self):
        """Test integration status reporting."""
        status = get_integration_status()

        required_keys = ['design_model_available', 'physics_engine_available',
                        'integration_version', 'fallback_mode']
        for key in required_keys:
            assert key in status

        assert isinstance(status['design_model_available'], bool)
        assert isinstance(status['physics_engine_available'], bool)
        assert isinstance(status['fallback_mode'], bool)

    def test_simulation_safe_execution(self, test_ui_config):
        """Test safe simulation execution (works with or without physics engine)."""
        result = run_simulation_safe(test_ui_config, Po_mbar=300, Qw_mlhr=5.0)

        assert result.success is not None  # Should be True or False
        assert isinstance(result.data, dict)
        assert isinstance(result.used_mock_data, bool)
        assert result.computation_time is not None
        assert result.computation_time > 0

        # Check that key results are present
        expected_keys = ['Nmc', 'active_fraction', 'D_pred_um', 'f_pred_mean']
        for key in expected_keys:
            assert key in result.data

    def test_mock_data_generation(self, test_ui_config):
        """Test that mock data generation produces reasonable results."""
        # Force mock mode by testing without physics engine
        from integration.physics_wrapper import generate_mock_simulation_result

        mock_result = generate_mock_simulation_result(test_ui_config, Po_mbar=300, Qw_mlhr=5.0)

        # Check reasonable ranges
        assert 50 <= mock_result['Nmc'] <= 200  # Reasonable number of channels
        assert 0.5 <= mock_result['active_fraction'] <= 1.0  # Reasonable active fraction
        assert 1 <= mock_result['D_pred_um'] <= 50  # Reasonable droplet size
        assert 0.1 <= mock_result['f_pred_mean'] <= 1000  # Reasonable frequency


class TestCacheManager:
    """Test simulation result caching."""

    def setup_method(self):
        """Clear cache before each test."""
        clear_cache()

    def test_cache_key_generation(self):
        """Test cache key generation consistency."""
        config1 = {"a": 1, "b": {"c": 2}}
        config2 = {"b": {"c": 2}, "a": 1}  # Same content, different order

        key1 = _generate_cache_key(config1, Po_mbar=200)
        key2 = _generate_cache_key(config2, Po_mbar=200)

        assert key1 == key2  # Should be same despite different order

        # Different parameters should give different keys
        key3 = _generate_cache_key(config1, Po_mbar=300)
        assert key1 != key3

    def test_cache_miss_and_hit(self):
        """Test cache miss and hit scenarios."""
        config = {"test": "config"}
        result = {"test": "result"}

        # Test miss
        cached = get_cached_result(config, Po_mbar=200)
        assert cached is None

        # Cache result
        cache_simulation_result(config, result, Po_mbar=200)

        # Test hit
        cached = get_cached_result(config, Po_mbar=200)
        assert cached is not None
        assert cached["test"] == "result"

    def test_cache_statistics(self):
        """Test cache statistics tracking."""
        config = {"test": "config"}
        result = {"test": "result"}

        # Initial stats
        stats = get_cache_stats()
        assert stats['hits'] == 0
        assert stats['misses'] == 0

        # Cache miss
        get_cached_result(config, Po_mbar=200)
        stats = get_cache_stats()
        assert stats['misses'] == 1

        # Cache and hit
        cache_simulation_result(config, result, Po_mbar=200)
        get_cached_result(config, Po_mbar=200)
        stats = get_cache_stats()
        assert stats['hits'] == 1

    def test_cache_mutation_protection(self):
        """Test that cached results are protected from mutation."""
        config = {"test": "config"}
        original_result = {"value": 100}

        # Cache result
        cache_simulation_result(config, original_result, Po_mbar=200)

        # Get cached result and modify it
        cached = get_cached_result(config, Po_mbar=200)
        cached["value"] = 999

        # Get cached result again - should be unchanged
        cached_again = get_cached_result(config, Po_mbar=200)
        assert cached_again["value"] == 100  # Original value preserved


# Integration test that combines multiple components
class TestFullIntegration:
    """Test full integration workflow."""

    def test_end_to_end_workflow(self):
        """Test complete workflow from UI config to cached results."""
        # Start with UI config
        ui_config = {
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

        # Clear cache
        clear_cache()

        # Run simulation (should be cache miss)
        result1 = run_simulation_safe(ui_config, Po_mbar=300, Qw_mlhr=5.0)
        assert result1.success is not None

        # Check that result was cached
        cached_result = get_cached_result(ui_config, Po_mbar=300, Qw_mlhr=5.0)
        assert cached_result is not None

        # Run same simulation again (should be cache hit if using physics engine)
        # Note: Mock mode doesn't use cache, so this mainly tests the integration
        result2 = run_simulation_safe(ui_config, Po_mbar=300, Qw_mlhr=5.0)
        assert result2.success is not None

        # Results should be consistent
        assert result1.data.keys() == result2.data.keys()


if __name__ == "__main__":
    # Run tests directly
    pytest.main([__file__, "-v"])