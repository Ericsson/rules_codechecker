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
Macro for generating caching verification tests.

Each caching_test() generates a bazel_integration_test (from
rules_bazel_integration_test) that runs caching_runner.py, which:
    1. Copies the workspace under test.
    2. Builds a codechecker_test target to prime the cache.
    3. Modifies a source file.
    4. Rebuilds with --subcommands.
    5. Asserts the expected number of CodeChecker actions re-ran.

Example:
    caching_test(
        name = "my_caching_test",
        target_name = "codechecker_caching",
        file_to_modify = "secondary.cc",
        expected_action_count = 1,
    )
"""

load("@bazel_binaries//:defs.bzl", "bazel_binaries")
load(
    "@rules_bazel_integration_test//bazel_integration_test:defs.bzl",
    "bazel_integration_test",
    "integration_test_utils",
)

def caching_test(
        name,
        target_name,
        file_to_modify,
        expected_action_count,
        tags = [],
        **kwargs):
    """Generate an integration test that verifies CodeChecker caching behavior.

    Args:
        name: Test name.
        target_name: The codechecker_test target to build in the inner workspace.
        file_to_modify: Source file to modify between builds.
        expected_action_count: Expected number of CodeChecker actions on rebuild.
        tags: Additional test tags.
        **kwargs: Forwarded to bazel_integration_test.
    """
    bazel_integration_test(
        name = name,
        bazel_binaries = bazel_binaries,
        bazel_version = bazel_binaries.versions.current,
        env = {
            "CACHING_EXPECTED_ACTION_COUNT": str(expected_action_count),
            "CACHING_FILE_TO_MODIFY": file_to_modify,
            "CACHING_TARGET_NAME": target_name,
        },
        tags = [
            # The default tags contain "manual", which would exclude the
            # tests from `bazel test //...`.
            tag
            for tag in integration_test_utils.DEFAULT_INTEGRATION_TEST_TAGS
            if tag != "manual"
        ] + [
            "no-sandbox",
            "unit",
            "integration",
        ] + tags,
        test_runner = "//test/unit/caching:caching_runner",
        workspace_files = integration_test_utils.glob_workspace_files("workspace"),
        workspace_path = "workspace",
        **kwargs
    )
