# Copyright 2023 Ericsson AB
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

load("@rules_python//python:py_library.bzl", "py_library")

exports_files(["grep_check.py"])

# Helpers shared by the rules_bazel_integration_test test runners.
py_library(
    name = "integration_test_common",
    testonly = True,
    srcs = ["integration_test_common.py"],
    imports = ["."],
    visibility = [
        "//test/foss:__subpackages__",
        "//test/unit:__subpackages__",
    ],
)
