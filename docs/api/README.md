# Scaffold interfaces

The [command script](../../scripts/01_process_data.py) accepts
`--config PATH`. Its default is `config/default.yaml` from the caller's
current directory. Relative paths in the YAML also resolve from the caller's
current directory. See the [configuration reference](../configuration.md)
and [temporary smoke workflow](../development.md#smoke-workflow).

The command checks that the raw input directory exists, creates the configured
processed directory, and appends records to `01_process_data.log` under the
configured log directory. It reports scaffold status on standard output.
The command exits with status 1 when the configured raw directory is absent.
A YAML load failure or invalid configuration also exits with status 1 and
reports the error on standard error without creating log or output
directories. Invalid configurations include missing or wrongly typed sections
and fields, an unknown logging level, paths that cannot be resolved,
`import_path.logs` or `import_path.data_processed` equal to or nested under
`import_path.data_raw`, and `import_path.logs` overlapping
`import_path.data_processed`.

The template ships no importable package or analysis pipeline. The Python
functions in the script implement configuration, logging, and directory
checks. The scaffold does not read or transform the raw files.

- [Generated API index](index.md)
