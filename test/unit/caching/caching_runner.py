# Copyright 2026 Ericsson AB
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

"""
Test runner for rules_bazel_integration_test based caching tests.

Verifies that Bazel correctly caches (or re-runs) CodeChecker analysis
actions when a source file is modified.

The integration test framework provides:
    BIT_BAZEL_BINARY: absolute path of the Bazel binary under test.
    BIT_WORKSPACE_DIR: absolute path of the workspace under test (read-only
        symlinks to the sources, so it is copied before it is modified).

The test is parametrized by the following environment variables:
    CACHING_TARGET_NAME: name of the codechecker_test target to build.
    CACHING_FILE_TO_MODIFY: source file to modify between builds.
    CACHING_EXPECTED_ACTION_COUNT: expected number of CodeChecker actions
        that re-run after the modification.
"""

import os
import sys

from integration_test_common import run_bazel, scratch_workspace


def main() -> int:
    """Entry point."""
    target_name = os.environ["CACHING_TARGET_NAME"]
    file_to_modify = os.environ["CACHING_FILE_TO_MODIFY"]
    expected_action_count = int(os.environ["CACHING_EXPECTED_ACTION_COUNT"])

    inner_workspace = scratch_workspace()

    target = f"//:{target_name}"

    # First build: prime the cache
    result = run_bazel(["build", target], inner_workspace)
    if result.returncode != 0:
        print(f"FAILED: First build failed with exit code {result.returncode}")
        print(f"stderr: {result.stderr}")
        return 1

    # Modify the specified file
    file_path = os.path.join(inner_workspace, file_to_modify)
    try:
        with open(file_path, "a", encoding="utf-8") as f:
            f.write("//test")
    except FileNotFoundError:
        print(f"FAILED: File not found: {file_path}")
        return 1

    # Second build: check which actions re-run
    result = run_bazel(["build", target, "--subcommands"], inner_workspace)
    if result.returncode != 0:
        print(
            f"FAILED: Second build failed with exit code {result.returncode}"
        )
        print(f"stderr: {result.stderr}")
        return 1

    # Count CodeChecker actions in subcommands output
    search_pattern = (
        f"SUBCOMMAND: # {target} [action 'CodeChecker"
    )
    action_count = result.stderr.count(search_pattern)

    if action_count != expected_action_count:
        print(
            f"FAILED: Expected {expected_action_count} "
            f"CodeChecker action(s), got {action_count}"
        )
        print(f"Search pattern: {search_pattern}")
        print(f"stderr:\n{result.stderr}")
        return 1

    print(
        f"PASSED: Found {action_count} CodeChecker action(s) "
        f"as expected."
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
