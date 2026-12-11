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

# Both the monolithic and the per_file rules must analyze targets which are
# wrapped by a rule that does not provide CcInfo itself (e.g. linking or
# packaging rules). The sources are found through the aspect on "deps".

load("@rules_cc//cc:defs.bzl", "cc_library")
load("//:defs.bzl", "codechecker_test")
load("//test/unit:unit_test.bzl", "unit_test")
load(":wrapper.bzl", "wrapper")

cc_library(
    name = "lib",
    srcs = ["main.cpp"],
)

wrapper(
    name = "wrapped",
    deps = [":lib"],
)

codechecker_test(
    name = "wrapped_codechecker",
    tags = ["manual"],  # test should fail
    targets = [":wrapped"],
)

codechecker_test(
    name = "wrapped_per_file",
    per_file = True,
    tags = ["manual"],  # test should fail
    targets = [":wrapped"],
)

unit_test(
    name = "wrapped_codechecker_test",
    contains = ["Division by zero"],
    data = [":wrapped_codechecker"],
    files = "test/unit/wrapped_target/wrapped_codechecker/**/*.plist",
    require_patterns_in_each_file = False,
)

unit_test(
    name = "wrapped_per_file_test",
    contains = ["Division by zero"],
    data = [":wrapped_per_file"],
    files = "test/unit/wrapped_target/wrapped_per_file/**/*.plist",
    require_patterns_in_each_file = False,
)
