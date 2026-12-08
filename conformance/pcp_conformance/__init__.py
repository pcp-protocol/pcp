"""PCP conformance suite: v0.3, and v0.4 as it is drafted.

Black-box checks of a PCP server against docs/conformance.md. Each check
cites the requirement ids it verifies; see conformance/README.md.
Requirements tagged `v0.4` run only with --pcp-version 0.4, or against a
server whose context document announces 0.4.
"""

__version__ = "0.4.0.dev0"
