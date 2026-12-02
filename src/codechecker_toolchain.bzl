"""
This file provides the toolchain rule for CodeChecker
"""

CodeCheckerInfo = provider(
    doc = "This provider provides the executable path for CodeChecker and its related tools",
    fields = {
        "clang_tidy": "clang-tidy executable",
        "clangsa": "Clang executable",
        "codechecker": "CodeChecker executable",
        "runfiles": "Depset of files needed to run the tools: the three executables " +
                    "plus their transitive data_runfiles. Pass to `tools` in " +
                    "ctx.actions.run and include in test runfiles.",
    },
)

def _codechecker_toolchain_impl(ctx):
    tool_files = depset(
        direct = [
            ctx.executable.clangsa,
            ctx.executable.clang_tidy,
        ],
        transitive = [
            # We also collect files necessary for these programs to run.
            # Those files should be declared with `data = [...]`
            # in the executable's target.
            ctx.attr.codechecker[DefaultInfo].default_runfiles.files,
            ctx.attr.clangsa[DefaultInfo].data_runfiles.files,
            ctx.attr.clang_tidy[DefaultInfo].data_runfiles.files,
        ],
    )
    toolchain_info = platform_common.ToolchainInfo(
        codecheckerinfo = CodeCheckerInfo(
            codechecker = ctx.executable.codechecker,
            clang_tidy = ctx.executable.clang_tidy,
            clangsa = ctx.executable.clangsa,
            # CodeChecker is a (py_console_script_binary) launcher.
            # It has a FilesToRunProvider which cannot be mixed with other
            # runfiles in a depset. This is why we store it in a list instead.
            runfiles = [
                ctx.attr.codechecker[DefaultInfo].files_to_run,
                tool_files,
            ],
        ),
    )
    return [toolchain_info]

codechecker_toolchain = rule(
    implementation = _codechecker_toolchain_impl,
    attrs = {
        "clang_tidy": attr.label(
            default = "@default_codechecker_tools//:clang_tidy",
            doc = "Executable target for `clang-tidy`.",
            executable = True,
            cfg = "exec",
        ),
        "clangsa": attr.label(
            default = "@default_codechecker_tools//:clang",
            doc = "Executable target for `clang`, used for Clang Static Analyzer.",
            executable = True,
            cfg = "exec",
        ),
        "codechecker": attr.label(
            default = "//src/codechecker_pip:CodeChecker",
            doc = "Executable target for `CodeChecker`.",
            executable = True,
            cfg = "exec",
        ),
    },
)
