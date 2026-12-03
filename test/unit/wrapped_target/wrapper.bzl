"""A rule that wraps C/C++ targets but does not provide CcInfo itself"""

def _wrapper_impl(ctx):
    return [
        DefaultInfo(
            files = depset(
                transitive = [
                    dep[DefaultInfo].files
                    for dep in ctx.attr.deps
                ],
            ),
        ),
    ]

wrapper = rule(
    implementation = _wrapper_impl,
    attrs = {
        "deps": attr.label_list(),
    },
)
