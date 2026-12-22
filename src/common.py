"""
Common utilities for running codechecker.
This module is shared between the "per_file_script.py"
and "codechecker_script.py" files.
"""

import logging
import shlex
import subprocess
import sys
import os
import json
import plistlib


def setup_logging(verbosity, codechecker_log):
    """Setup logging parameters for execution session"""
    if verbosity == "INFO":
        log_level = logging.INFO
    elif verbosity == "WARN":
        log_level = logging.WARN
    else:
        log_level = logging.DEBUG
    log_format = "[codechecker] %(levelname)5s: %(message)s"

    if codechecker_log:
        logging.basicConfig(
            filename=codechecker_log, level=log_level, format=log_format
        )
    else:
        logging.basicConfig(level=log_level, format=log_format)


def build_env(env, log, clang, clang_tidy):
    """
    Return environment to run codechecker in.

    Args:
        env (list): Environment variables
        log (str): Path to the log file
        clang (str): Path to the clang executable
        clang_tidy (str): Path to the clang-tidy executable
    """
    new_env = os.environ.copy()
    for entry in env:
        if "=" not in entry:
            fail(log, f"Environment entry is not KEY=VALUE: {entry}")
        key, value = entry.split("=", 1)
        new_env[key] = value
    # Note: This is a workaround, CodeChecker requires the PATH to be set
    if "PATH" not in new_env:
        new_env["PATH"] = "/bin"
    if new_env.get("CC_ANALYZERS_FROM_PATH"):
        logging.debug("CC_ANALYZERS_FROM_PATH is set: use analyzers from PATH")
    elif new_env.get("CC_ANALYZER_BIN"):
        logging.debug("CC_ANALYZER_BIN is set by the configuration")
    else:
        new_env["CC_ANALYZER_BIN"] = f"clangsa:{clang};clang-tidy:{clang_tidy}"
    logging.debug("env: %s", str(new_env))
    return new_env


def execute(codechecker_log, cmd, env=None, codes=None):
    """
    Execute CodeChecker commands

    Args:
        codechecker_log (str): Path to the log file
        cmd (str): Command to execute
        env (dict): Environment variables
        codes (list): List of expected exit codes
    """
    if codes is None:
        codes = [0]
    with subprocess.Popen(
        cmd,
        env=env,
        shell=True,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    ) as process:
        stdout, stderr = process.communicate()
        stdout = stdout.decode("utf-8")
        stderr = stderr.decode("utf-8")
        if process.returncode not in codes:
            fail(
                codechecker_log,
                f"\ncommand: {cmd}\nstdout: {stdout}\nstderr: {stderr}\n",
            )
        logging.debug("Executing: %s", cmd)
        # logging.debug("Output:\n\n%s\n", stdout)
    return stdout


def read_file(codechecker_log, filename):
    """Read text file and return its contents"""
    if not os.path.isfile(filename):
        fail(codechecker_log, f"File not found: {filename}")
    with open(filename, encoding="utf-8") as handle:
        return handle.read()


def fail(codechecker_log, message, exit_code=1):
    """Print error message and return exit code"""
    logging.error(message)
    print()
    print("*" * 50)
    print("codechecker script execution FAILED!")
    if codechecker_log:
        print(f"See: {codechecker_log}")
        print("*" * 50)
        try:
            with open(codechecker_log, encoding="utf-8") as log_file:
                print(log_file.read())
        except IOError:
            print("File not accessible")
    else:
        print(message)
    print("*" * 50)
    print()
    sys.exit(exit_code)


def separator(method="info"):
    """Print log separator line to logging.info() or other logging methods"""
    getattr(logging, method)("#" * 23)


def stage(title, method="info"):
    """Print stage title into log"""
    separator(method)
    getattr(logging, method)("### " + title)
    separator(method)


# pylint: disable=too-many-arguments,too-many-positional-arguments
def parse(
    input_dir, codechecker, config, env, log, clang, clang_tidy
):
    """
    Run CodeChecker parse commands

    Args:
        input_dir (str): Path to the input directory
        codechecker (str): Path to the CodeChecker binary
        config (str): Path to the CodeChecker configuration file
        env (list): Environment variables
        log (str): Path to the log file
        clang (str): Path to the clang executable
        clang_tidy (str): Path to the clang-tidy executable
    """
    stage("CodeChecker parse:")
    env = build_env(env, log, clang, clang_tidy)
    logging.info("CodeChecker parse -e json")
    codechecker_parse = f"{codechecker} parse --config " f"{config} {input_dir}"
    # Save results to JSON file
    command = (
        f"{codechecker_parse} --export=json > " f"{input_dir}/result.json"
    )
    execute(log, command, env=env, codes=[0, 2])
    # Save results as HTML report
    logging.info("CodeChecker parse -e html")
    command = (
        codechecker_parse + " --export=html --output=" + input_dir + "/report"
    )
    execute(log, command, env=env, codes=[0, 2])
    # Save results to text file
    logging.info("CodeChecker parse to text result")
    result_file = input_dir + "/result.txt"
    command = codechecker_parse + " > " + result_file
    execute(log, command, env=env, codes=[0, 2])
    logging.info("Result:\n\n%s\n", read_file(log, result_file))


def check_results(output_dir, log, severities):
    """
    Filter CodeChecker results by severity level, fail on provided severities.

    Args:
        output_dir (str): Path to the output directory
        log (str): Path to the log file
        severities (str): Comma separated list of defect severities
                          or checker names to fail on.
    """
    stage("Checking result:")
    # Get results file and read it
    logging.info("Find CodeChecker results in bazel-bin")
    logging.info("      all artifacts: %s/", output_dir)
    logging.info("      HTML report:   %s/report/index.html", output_dir)
    logging.info("      result file:   %s/result.txt", output_dir)
    report_data = json.loads(read_file(log, output_dir + "/result.json"))
    logging.info(
        "Results: \n\n%s\n", read_file(log, output_dir + "/result.txt")
    )
    reports = report_data.get("reports", [])
    # Collect defect severities to detect
    if severities is None:
        fail(
            log,
            "CodeChecker defect severities are invalid: " f"{str(severities)}",
        )
    severities = shlex.split(severities)  # pyright: ignore[reportArgumentType]
    # Add HIGH severity by default
    if not severities:
        severities.append("HIGH")
    # We should always detect CRITICAL defects
    if "CRITICAL" not in severities:
        severities.append("CRITICAL")
    logging.debug("Severities: %s", str(severities))
    issues = dict.fromkeys(severities, 0)
    logging.debug("Issues: %s", str(issues))
    for report in reports:
        severity = report.get("severity")
        checker_name = report.get("checker_name", "unknown")
        if severity in issues or checker_name in issues:
            # We need to increment the key that was actually found.
            matched_key = severity if severity in issues else checker_name
            issues[matched_key] += 1
            logging.debug(
                "   %s : %s = %d:%d",
                severity,
                checker_name,
                report.get("file", {}).get("path", "unknown"),
                report.get("line", "?"),
            )
    logging.info("Defects: %s", str(issues))
    # Check collected defects
    passed = True
    conclusion = ""
    for issue, num in issues.items():
        if num > 0:
            passed = False
            conclusion += f"{issue:>15} : {num}\n"
    if passed:
        logging.info("No defects found by CodeChecker")
    else:
        fail(log, f"CodeChecker found defects:\n{conclusion}")


def _has_critical_error_report(plist_data):
    """Return True if a parsed plist contains a clang-diagnostic-error."""
    for diag in plist_data.get("diagnostics") or []:
        if isinstance(diag, dict):
            if diag.get("check_name") == "clang-diagnostic-error":
                return True
    return False


def _collect_reported_error_sources(output_dir):
    """
    Scan plist files in output_dir for clang-diagnostic-error reports.

    Returns a tuple of (reported_paths, reported_basenames) for sources
    that already have a CRITICAL error report on disk.
    """
    reported_paths = set()
    reported_basenames = set()
    if not output_dir or not os.path.isdir(output_dir):
        return reported_paths, reported_basenames

    for entry in os.listdir(output_dir):
        if not entry.endswith(".plist"):
            continue
        plist_path = os.path.join(output_dir, entry)
        if not os.path.isfile(plist_path):
            continue
        try:
            with open(plist_path, "rb") as handle:
                plist_data = plistlib.load(handle)
        except (plistlib.InvalidFileException, OSError, ValueError):
            continue
        if not isinstance(plist_data, dict):
            continue
        if not _has_critical_error_report(plist_data):
            continue

        for file_path in plist_data.get("files") or []:
            reported_paths.add(os.path.normpath(file_path))
            if os.path.exists(file_path):
                reported_paths.add(os.path.realpath(file_path))

        # CodeChecker names plists "<source_basename>_<analyzer>_<hash>.plist".
        # Recording the basename also covers compile errors reported in an
        # included header where the main TU is not listed in plist["files"].
        parts = entry.rsplit("_", 2)
        if len(parts) == 3 and parts[0]:
            reported_basenames.add(parts[0])

    return reported_paths, reported_basenames


def _is_source_reported(source, reported_paths, reported_basenames):
    """Return True if source matches a collected error report."""
    if os.path.normpath(source) in reported_paths:
        return True
    if os.path.exists(source) and os.path.realpath(source) in reported_paths:
        return True
    return os.path.basename(source) in reported_basenames


def _format_analyzer_failure(
    analyzer, stats, reported_paths, reported_basenames
):
    """Return a formatted failure line for an analyzer, or None."""
    failed_count = stats.get("failed", 0)
    failed_sources = stats.get("failed_sources", [])
    unreported = [
        src for src in failed_sources
        if not _is_source_reported(src, reported_paths, reported_basenames)
    ]
    reported_count = len(failed_sources) - len(unreported)
    remaining = max(len(unreported), failed_count - reported_count)
    if remaining <= 0:
        return None
    sources = ", ".join(unreported)
    detail = f" ({sources})" if sources else ""
    return f"  {analyzer}: {remaining} failed{detail}"


def check_metadata_failures(metadata_path, log):
    """
    Fail the build if CodeChecker's metadata.json reports any failed analyses
    that did not produce a clang-diagnostic-error report in the output dir.

    Args:
        metadata_path (str): Path to metadata.json produced by CodeChecker.
        log (str): Path to the log file.
    """
    if not os.path.isfile(metadata_path):
        return
    with open(metadata_path, encoding="utf-8") as handle:
        metadata = json.load(handle)
    if not metadata:
        return

    reported_paths, reported_basenames = _collect_reported_error_sources(
        os.path.dirname(metadata_path)
    )

    failures = []
    for tool in metadata.get("tools", []):
        for analyzer, data in tool.get("analyzers", {}).items():
            failure = _format_analyzer_failure(
                analyzer,
                data.get("analyzer_statistics", {}),
                reported_paths,
                reported_basenames,
            )
            if failure:
                failures.append(failure)

    if failures:
        summary = "\n".join(failures)
        fail(
            log,
            f"CodeChecker failed to analyze some files:\n{summary}\n"
            "Make sure that the target can be built first",
        )
