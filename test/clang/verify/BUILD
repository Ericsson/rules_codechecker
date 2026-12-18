load("@rules_cc//cc:defs.bzl", "cc_library")
load("//:defs.bzl", "clang_analyze_test", "clang_tidy_test")

cc_library(
    name = "clean_lib",
    srcs = ["clean.cc"],
)

cc_library(
    name = "defect_lib",
    srcs = ["defect.cc"],
    tags = ["manual"],
)

# The analysis of a defect free source reports nothing, so the test passes
clang_tidy_test(
    name = "clean_tidy",
    targets = [":clean_lib"],
)

clang_analyze_test(
    name = "clean_analyze",
    targets = [":clean_lib"],
)

# The analysis of the defect source reports findings, so its test fails.
# It is run by must_fail.sh, which turns the failure into a passing test.
clang_tidy_test(
    name = "defect_tidy",
    tags = ["manual"],
    targets = [":defect_lib"],
)

clang_analyze_test(
    name = "defect_analyze",
    tags = ["manual"],
    targets = [":defect_lib"],
)

sh_test(
    name = "defect_tidy_fails",
    srcs = ["must_fail.sh"],
    args = ["$(location :defect_tidy)"],
    data = [":defect_tidy"],
)

sh_test(
    name = "defect_analyze_fails",
    srcs = ["must_fail.sh"],
    args = ["$(location :defect_analyze)"],
    data = [":defect_analyze"],
)
