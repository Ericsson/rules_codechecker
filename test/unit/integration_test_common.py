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
Shared helpers for rules_bazel_integration_test test runners.

The workspaces under test are stored in the repository with their build files
named BUILD.bazel.in (so they are not nested packages of rules_codechecker)
and without a local_path_override for rules_codechecker (as its path is only
known at runtime). setup_workspace() turns such a directory into a usable
Bazel workspace.
"""

import os
import shutil
import subprocess
import sys

_LOCAL_PATH_OVERRIDE = """
local_path_override(
    module_name = "rules_codechecker",
    path = "{repo_root}",
)
"""


def find_repo_root() -> str:
    """Find the real path to the rules_codechecker repository root.

    Follows runfiles symlinks to resolve the actual source location.
    """
    script_real_path = os.path.realpath(__file__)
    # Script is at <repo>/test/unit/integration_test_common.py
    # so repo root is 3 levels up (file -> unit -> test -> root)
    repo_root = os.path.dirname(
        os.path.dirname(os.path.dirname(script_real_path))
    )
    if os.path.isfile(os.path.join(repo_root, "MODULE.bazel")):
        return repo_root
    print("FAILED: Cannot find rules_codechecker repo root")
    print(f"  script_real_path: {script_real_path}")
    print(f"  computed root: {repo_root}")
    sys.exit(1)


def setup_workspace(source_dir: str, target_dir: str) -> None:
    """Copy the workspace under test and point it to this repository."""
    # The files of the workspace under test are symlinks to the real sources,
    # which must not be modified. Dereference them while copying.
    shutil.copytree(source_dir, target_dir, symlinks=False)
    # Build files are stored as BUILD.bazel.in so that the workspace under
    # test is not a nested package of rules_codechecker.
    for root, _, files in os.walk(target_dir):
        if "BUILD.bazel.in" in files:
            os.rename(os.path.join(root, "BUILD.bazel.in"),
                      os.path.join(root, "BUILD.bazel"))
    with open(os.path.join(target_dir, "MODULE.bazel"), "a",
              encoding="utf-8") as module_file:
        module_file.write(
            _LOCAL_PATH_OVERRIDE.format(repo_root=find_repo_root()))


def scratch_workspace() -> str:
    """Copy the workspace under test (BIT_WORKSPACE_DIR) to TEST_TMPDIR.

    Returns the path of the copy, which can be safely modified.
    """
    test_tmpdir = os.environ.get("TEST_TMPDIR")
    if not test_tmpdir:
        print("FAILED: TEST_TMPDIR not set (not running under bazel test?)")
        sys.exit(1)
    workspace = os.path.join(test_tmpdir, "scratch_workspace")
    setup_workspace(os.environ["BIT_WORKSPACE_DIR"], workspace)
    return workspace


def run_bazel(args: list[str],
              cwd: str) -> subprocess.CompletedProcess:
    """Run the Bazel under test (BIT_BAZEL_BINARY) with args in cwd."""
    env = os.environ.copy()
    # Remove TEST_TMPDIR so the inner bazel doesn't inherit it
    # (otherwise it gets a 15s idle timeout and wrong output root)
    env.pop("TEST_TMPDIR", None)
    return subprocess.run(
        [os.environ["BIT_BAZEL_BINARY"]] + args,
        capture_output=True,
        text=True,
        cwd=cwd,
        env=env,
        check=False,
    )
