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

# The skipfile must match the path Bazel uses for a source.
# A symlinked source must be skipped by its own path, not the path it points to.

load("@rules_cc//cc:defs.bzl", "cc_library")
load("//:defs.bzl", "codechecker_test")

cc_library(
    name = "lib",
    srcs = ["link.cpp"],  # We use symlink instead of main.cpp
    tags = ["manual"],
)

codechecker_test(
    name = "skip_symlink",
    skip = ["-*test/unit/symlink/link.cpp"],  # Skip by symlink
    targets = [":lib"],
)
