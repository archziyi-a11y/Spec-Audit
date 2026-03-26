"""
Configuration Loader for Project Prometheus
Loads and manages configuration from YAML files with environment overrides.
"""

import json
import os
import sys
from pathlib import Path
from typing import Any, Dict, Optional

import yaml
from pydantic import BaseModel, Field, field_validator


class GradientWeightsConfig(BaseModel):
    """Gradient weights configuration."""
    semantic: float = Field(default=0.35, ge=0.0, le=1.0)
    topological: float = Field(default=0.40, ge=0.0, le=1.0)
    oracle: float = Field(default=0.25, ge=0.0, le=1.0)

    @field_validator('semantic', 'topological', 'oracle')
    @classmethod
    def validate_weight(cls, v):
        """Validate weight is between 0 and 1."""
        if not 0.0 <= v <= 1.0:
            raise ValueError(f"Weight must be between 0.0 and 1.0, got {v}")
        return v

    def normalize(self) -> "GradientWeightsConfig":
        """Normalize weights to sum to 1.0."""
        total = self.semantic + self.topological + self.oracle
        if total == 0:
            return GradientWeightsConfig()
        return GradientWeightsConfig(
            semantic=self.semantic / total,
            topological=self.topological / total,
            oracle=self.oracle / total
        )


class OptimizationConfig(BaseModel):
    """Optimization parameters configuration."""
    max_iterations: int = Field(default=10, ge=1, le=100)
    convergence_threshold: float = Field(default=0.95, ge=0.0, le=1.0)
    learning_rate: float = Field(default=0.1, ge=0.0, le=1.0)


class HITLConfig(BaseModel):
    """Human-in-the-Loop configuration."""
    enabled: bool = True
    timeout_seconds: int = Field(default=300, ge=10, le=3600)
    decision_points: list[str] = Field(default_factory=lambda: [
        "pre_optimization",
        "convergence_check",
        "high_severity"
    ])
    severity_threshold: float = Field(default=0.8, ge=0.0, le=1.0)


class LoggingConfig(BaseModel):
    """Logging configuration."""
    level: str = Field(default="INFO")
    format: str = Field(default="text")  # text or json

    @field_validator('level')
    @classmethod
    def validate_level(cls, v):
        """Validate logging level."""
        valid_levels = ["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]
        if v.upper() not in valid_levels:
            raise ValueError(f"Invalid logging level: {v}. Must be one of {valid_levels}")
        return v.upper()

    @field_validator('format')
    @classmethod
    def validate_format(cls, v):
        """Validate logging format."""
        if v not in ["text", "json"]:
            raise ValueError(f"Invalid logging format: {v}. Must be 'text' or 'json'")
        return v


class PrometheusConfig(BaseModel):
    """
    Main Prometheus configuration.

    Loaded from YAML files with environment-specific overrides.
    """
    version: str = "1.0.0"

    # Core configurations
    gradients: Dict[str, Any] = Field(default_factory=dict)
    optimization: Dict[str, Any] = Field(default_factory=dict)
    hitl: Dict[str, Any] = Field(default_factory=dict)
    logging: Dict[str, Any] = Field(default_factory=dict)

    # Additional configurations (stored as raw dict for flexibility)
    system: Dict[str, Any] = Field(default_factory=dict)
    mcp_bus: Dict[str, Any] = Field(default_factory=dict)
    agents: Dict[str, Any] = Field(default_factory=dict)
    galois: Dict[str, Any] = Field(default_factory=dict)
    storage: Dict[str, Any] = Field(default_factory=dict)
    performance: Dict[str, Any] = Field(default_factory=dict)
    development: Dict[str, Any] = Field(default_factory=dict)
    production: Dict[str, Any] = Field(default_factory=dict)
    cli: Dict[str, Any] = Field(default_factory=dict)
    security: Dict[str, Any] = Field(default_factory=dict)
    integrations: Dict[str, Any] = Field(default_factory=dict)
    experimental: Dict[str, Any] = Field(default_factory=dict)

    # LLM and Web Search configurations
    llm: Dict[str, Any] = Field(default_factory=dict)
    web_search: Dict[str, Any] = Field(default_factory=dict)

    def get_gradient_weights(self) -> GradientWeightsConfig:
        """Get and validate gradient weights."""
        weights_dict = self.gradients.get("weights", {})
        weights = GradientWeightsConfig(**weights_dict)
        return weights.normalize()

    def get_optimization_config(self) -> OptimizationConfig:
        """Get optimization configuration."""
        return OptimizationConfig(**self.optimization)

    def get_hitl_config(self) -> HITLConfig:
        """Get HITL configuration."""
        return HITLConfig(**self.hitl)

    def get_logging_config(self) -> LoggingConfig:
        """Get logging configuration."""
        return LoggingConfig(**self.logging)

    def get(self, key: str, default: Any = None) -> Any:
        """Get configuration value by dot-notation key."""
        keys = key.split(".")
        value = self.model_dump()

        for k in keys:
            if isinstance(value, dict):
                value = value.get(k)
                if value is None:
                    return default
            else:
                return default

        return value


class ConfigLoader:
    """
    Configuration loader with environment support.

    Supports:
    - YAML and JSON configuration files
    - Environment-specific overrides (dev, prod)
    - Environment variable overrides
    - Configuration validation
    """

    def __init__(self, config_dir: Optional[Path] = None):
        """
        Initialize config loader.

        Args:
            config_dir: Path to config directory (default: ./config)
        """
        if config_dir is None:
            # Auto-detect config directory
            config_dir = Path.cwd() / "config"
            if not config_dir.exists():
                # Try parent directory
                config_dir = Path.cwd().parent / "config"

        self.config_dir = Path(config_dir)
        self._config: Optional[PrometheusConfig] = None

    def load(
        self,
        environment: Optional[str] = None,
        config_file: Optional[Path] = None
    ) -> PrometheusConfig:
        """
        Load configuration.

        Args:
            environment: Environment name (dev, prod, etc.)
                        If None, reads from PROMETHEUS_ENV env var
            config_file: Custom config file path (overrides default)

        Returns:
            PrometheusConfig instance
        """
        # Determine environment
        if environment is None:
            environment = os.getenv("PROMETHEUS_ENV", "default")

        # Load base config
        if config_file:
            base_config = self._load_file(config_file)
        else:
            default_config = self.config_dir / "default.yaml"
            if not default_config.exists():
                raise FileNotFoundError(f"Default config not found: {default_config}")
            base_config = self._load_file(default_config)

        # Load environment-specific config
        if environment != "default":
            env_config_path = self.config_dir / "environments" / f"{environment}.yaml"
            if env_config_path.exists():
                env_config = self._load_file(env_config_path)
                base_config = self._deep_merge(base_config, env_config)

        # Apply environment variable overrides
        base_config = self._apply_env_overrides(base_config)

        # Validate and create config object
        self._config = PrometheusConfig(**base_config)

        return self._config

    def _load_file(self, path: Path) -> Dict[str, Any]:
        """Load configuration from YAML or JSON file."""
        if not path.exists():
            raise FileNotFoundError(f"Config file not found: {path}")

        with open(path, 'r', encoding='utf-8') as f:
            if path.suffix in ['.yaml', '.yml']:
                return yaml.safe_load(f) or {}
            elif path.suffix == '.json':
                return json.load(f)
            else:
                raise ValueError(f"Unsupported config file format: {path.suffix}")

    def _deep_merge(self, base: Dict, override: Dict) -> Dict:
        """Deep merge two dictionaries."""
        result = base.copy()

        for key, value in override.items():
            if key in result and isinstance(result[key], dict) and isinstance(value, dict):
                result[key] = self._deep_merge(result[key], value)
            else:
                result[key] = value

        return result

    def _apply_env_overrides(self, config: Dict[str, Any]) -> Dict[str, Any]:
        """
        Apply environment variable overrides.

        Environment variables in format:
        PROMETHEUS_<SECTION>_<KEY>=value

        Examples:
        PROMETHEUS_HITL_ENABLED=false
        PROMETHEUS_GRADIENTS_WEIGHTS_SEMANTIC=0.4
        PROMETHEUS_OPTIMIZATION_MAX_ITERATIONS=20
        """
        prefix = "PROMETHEUS_"

        for env_key, env_value in os.environ.items():
            if not env_key.startswith(prefix):
                continue

            # Parse key path
            key_path = env_key[len(prefix):].lower().split("_")

            # Parse value (auto-detect type)
            parsed_value = self._parse_env_value(env_value)

            # Apply to config
            self._set_nested_value(config, key_path, parsed_value)

        return config

    def _parse_env_value(self, value: str) -> Any:
        """Parse environment variable value to appropriate type."""
        # Boolean
        if value.lower() in ["true", "yes", "1"]:
            return True
        if value.lower() in ["false", "no", "0"]:
            return False

        # Number
        try:
            if "." in value:
                return float(value)
            return int(value)
        except ValueError:
            pass

        # String
        return value

    def _set_nested_value(self, config: Dict, key_path: list[str], value: Any):
        """Set nested dictionary value using key path."""
        current = config

        for key in key_path[:-1]:
            if key not in current:
                current[key] = {}
            elif not isinstance(current[key], dict):
                # If current value is not a dict, replace it
                current[key] = {}
            current = current[key]

        current[key_path[-1]] = value

    def get_config(self) -> Optional[PrometheusConfig]:
        """Get loaded configuration."""
        return self._config

    def reload(self, environment: Optional[str] = None) -> PrometheusConfig:
        """Reload configuration."""
        return self.load(environment=environment)


# Singleton instance
_config_loader: Optional[ConfigLoader] = None
_config: Optional[PrometheusConfig] = None


def get_config_loader(config_dir: Optional[Path] = None) -> ConfigLoader:
    """Get or create singleton config loader."""
    global _config_loader
    if _config_loader is None:
        _config_loader = ConfigLoader(config_dir)
    return _config_loader


def get_config(
    environment: Optional[str] = None,
    reload: bool = False
) -> PrometheusConfig:
    """
    Get loaded configuration (singleton).

    Args:
        environment: Environment name (only used on first load or reload)
        reload: Force reload configuration

    Returns:
        PrometheusConfig instance
    """
    global _config

    if _config is None or reload:
        loader = get_config_loader()
        _config = loader.load(environment=environment)

    return _config
