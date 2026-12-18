"""PCP conformance suite for PCP v0.4, and for v0.3 with --pcp-version 0.3.

Black-box checks of a PCP server against docs/conformance.md. Each check
cites the requirement ids it verifies; see conformance/README.md.
A run checks the version the context document announces, or the one named
with --pcp-version, against that version's requirements and schemas.
Requirements tagged `v0.4` are left out of a run for v0.3.
"""

__version__ = "0.4.0rc1"
