#!/usr/bin/env python3
"""
Example data processing script for the Bioinformatics Project Template.
This script demonstrates standard practices:
1. Loading and validating configuration from YAML.
2. Setting up standard logging output to the `logs/` directory.
3. Checking the raw input directory and creating the processed directory.
   Processing itself is a stub (`process_data`) that logs only — no data
   files are read or written.
"""

import os
import sys
import yaml
import logging
import argparse
from pathlib import Path


class ConfigError(ValueError):
    """Raised when the configuration schema or paths are invalid."""


def _require_mapping(config, key):
    value = config.get(key)
    if not isinstance(value, dict):
        raise ConfigError(f"'{key}' must be a mapping")
    return value


def _require_string(mapping, key, label):
    value = mapping.get(key)
    if not isinstance(value, str) or not value.strip():
        raise ConfigError(f"'{label}' must be a non-empty string")
    return value


def _resolve_path(value, label):
    try:
        # Output directories may not exist yet. Non-strict resolution alone
        # can silently keep a symlink loop on newer Python versions.
        if hasattr(os.path, "ALLOW_MISSING"):
            return Path(os.path.realpath(value, strict=os.path.ALLOW_MISSING))
        try:
            return Path(value).resolve(strict=True)
        except FileNotFoundError:
            return Path(value).resolve(strict=False)
    except (OSError, RuntimeError, ValueError) as exc:
        raise ConfigError(f"Could not resolve '{label}': {exc}") from exc


def _is_same_or_nested(path, parent):
    # os.path.samefile compares the underlying files, so case-variant spellings
    # of the same directory (as on APFS or NTFS) are treated as equal.
    if parent.exists():
        for candidate in (path, *path.parents):
            if not candidate.exists():
                continue
            try:
                if os.path.samefile(candidate, parent):
                    return True
            except OSError:
                continue
    return path == parent or parent in path.parents


def _validate_log_format(log_format):
    record = logging.LogRecord(
        "config", logging.INFO, __file__, 0, "probe", None, None
    )
    try:
        logging.Formatter(log_format).format(record)
    except (KeyError, TypeError, ValueError) as exc:
        raise ConfigError(f"Invalid 'logging.format' {log_format!r}: {exc}") from exc


def validate_config(config):
    """Validate the configuration schema and raw-data path boundaries."""
    if not isinstance(config, dict):
        raise ConfigError("Configuration must be a YAML mapping")

    import_path = _require_mapping(config, "import_path")
    logging_config = _require_mapping(config, "logging")
    processing = _require_mapping(config, "processing")

    raw_value = _require_string(import_path, "data_raw", "import_path.data_raw")
    processed_value = _require_string(
        import_path, "data_processed", "import_path.data_processed"
    )
    logs_value = _require_string(import_path, "logs", "import_path.logs")

    level_name = _require_string(logging_config, "level", "logging.level")
    if not isinstance(getattr(logging, level_name, None), int):
        raise ConfigError(
            f"Invalid 'logging.level' {level_name!r}; expected a logging level "
            "name such as INFO or DEBUG"
        )

    log_format = _require_string(logging_config, "format", "logging.format")
    _validate_log_format(log_format)

    threshold = processing.get("filtering_threshold")
    if isinstance(threshold, bool) or not isinstance(threshold, (int, float)):
        raise ConfigError("'processing.filtering_threshold' must be a number")

    raw_dir = _resolve_path(raw_value, "import_path.data_raw")
    processed_dir = _resolve_path(processed_value, "import_path.data_processed")
    logs_dir = _resolve_path(logs_value, "import_path.logs")

    for label, candidate in (
        ("import_path.data_processed", processed_dir),
        ("import_path.logs", logs_dir),
    ):
        if _is_same_or_nested(candidate, raw_dir):
            raise ConfigError(
                f"'{label}' ({candidate}) must not be the same as or inside "
                f"'import_path.data_raw' ({raw_dir})"
            )

    if _is_same_or_nested(logs_dir, processed_dir) or _is_same_or_nested(
        processed_dir, logs_dir
    ):
        raise ConfigError(
            f"'import_path.logs' ({logs_dir}) must not be the same as or nested "
            f"with 'import_path.data_processed' ({processed_dir})"
        )

    return config


def setup_logging(config):
    """Set up logging to file and console."""
    log_file = Path(config['import_path']['logs']) / '01_process_data.log'
    log_file.parent.mkdir(parents=True, exist_ok=True)
    
    logging.basicConfig(
        level=getattr(logging, config['logging']['level']),
        format=config['logging']['format'],
        handlers=[
            logging.FileHandler(log_file),
            logging.StreamHandler(sys.stdout)
        ]
    )
    return logging.getLogger(__name__)


def load_config(config_path):
    """Load the YAML configuration file."""
    with open(config_path, 'r') as f:
        return yaml.safe_load(f)


def process_data(config, logger):
    """Mock process function demonstrating file routing."""
    raw_dir = Path(config['import_path']['data_raw'])
    processed_dir = Path(config['import_path']['data_processed'])
    
    if not raw_dir.is_dir():
        raise FileNotFoundError(f"Raw data directory does not exist: {raw_dir}")
    processed_dir.mkdir(parents=True, exist_ok=True)
    
    logger.info(f"Raw data directory: {raw_dir}")
    logger.info(f"Filtering threshold set to: {config['processing']['filtering_threshold']}")
    logger.info(f"Targeting processed directory: {processed_dir}")
    
    logger.info("Scaffold smoke complete; no data files were read or processed.")


def main():
    parser = argparse.ArgumentParser(description="Smoke-check the bioinformatics scaffold (no data processing).")
    parser.add_argument('--config', type=str, default='config/default.yaml',
                        help='Path to the configuration file.')
    args = parser.parse_args()

    # Load and validate configuration before touching the filesystem
    try:
        config = load_config(args.config)
    except Exception as e:
        print(f"Error loading config {args.config}: {e}", file=sys.stderr)
        sys.exit(1)

    try:
        validate_config(config)
        logger = setup_logging(config)
    except ConfigError as e:
        print(f"Configuration error: {e}", file=sys.stderr)
        sys.exit(1)
    except OSError as e:
        print(f"Error setting up logging: {e}", file=sys.stderr)
        sys.exit(1)

    logger.info("Starting data processing script.")

    try:
        process_data(config, logger)
    except Exception as e:
        logger.error(f"Fatal error during processing: {e}", exc_info=True)
        sys.exit(1)
        
    logger.info("Script execution finished successfully.")


if __name__ == '__main__':
    main()
