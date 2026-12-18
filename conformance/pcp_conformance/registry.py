"""Requirement ids, checks and results.

Requirements come from docs/conformance.md, so the suite and the document
cannot drift apart: a check that cites an unknown id, or an id marked for
the suite (S or S+) that no check cites, fails the self-check.
"""
import pathlib
import re

# An installed copy carries the files it needs in ./data, laid out like the
# repository (docs/, schemas/, scripts/). A checkout uses the repository itself.
_DATA = pathlib.Path(__file__).resolve().parent / "data"
ROOT = _DATA if _DATA.is_dir() else pathlib.Path(__file__).resolve().parents[2]
REQUIREMENTS_DOC = ROOT / "docs" / "conformance.md"

# The PCP versions the suite knows, and the current one. A requirement tagged
# `v0.4` in its profile cell is new in v0.4; a run for v0.3 leaves it out.
VERSIONS = ("0.3", "0.4")
DEFAULT_VERSION = "0.4"

ROW = re.compile(r"^\|\s*([A-Z]+-\d+)\s*\|\s*(MUST|SHOULD)\s*\|(.*?)\|\s*([\d., ]+)\s*\|\s*([^|]+?)\s*\|\s*([A-Z+]+)\s*\|\s*$")


class Requirement:
    def __init__(self, rid, level, text, section, profile, check):
        self.id, self.level, self.text = rid, level, text.strip()
        self.section, self.profile, self.check = section.strip(), profile, check
        tags = [x.strip() for x in profile.split(",")]
        self.since = next((x[1:] for x in tags if re.fullmatch(r"v\d+\.\d+", x)), "0.3")
        # The profile cell without its version tag: "P, v0.4" is "P".
        self.base_profile = ", ".join(x for x in tags if not re.fullmatch(r"v\d+\.\d+", x))

    def applies(self, version):
        """True when the requirement is part of this PCP version."""
        return _vkey(self.since) <= _vkey(version)

    @property
    def suite(self):
        return self.check in ("S", "S+")


def _vkey(v):
    return tuple(int(x) for x in v.split("."))


def load_requirements(path=REQUIREMENTS_DOC):
    reqs = {}
    for line in path.read_text().splitlines():
        m = ROW.match(line)
        if m:
            r = Requirement(*m.groups())
            if r.id in reqs:
                raise ValueError(f"duplicate requirement id {r.id}")
            reqs[r.id] = r
    return reqs


CHECKS = []
STANDARD_TOOLS = (
    "profile_get", "profile_update", "memory_search", "memory_read", "memory_list", "memory_changes",
    "memory_write", "memory_propose", "review_list", "review_resolve", "partition_list",
    "context_brief", "audit_list", "export_create", "erase_request",
)


def check(*ids, tools=(), writes=False, needs=()):
    """Registers a check function covering requirement ids.

    tools: standard tools the check exercises (for the tool coverage rule).
    writes: the check writes test data and runs only with --allow-writes.
    needs: other preconditions, reported when they are missing.
    """
    def deco(fn):
        fn.ids, fn.tools, fn.writes, fn.needs = ids, tools, writes, needs
        CHECKS.append(fn)
        return fn
    return deco


class Finding:
    def __init__(self, rid, status, message="", skip_kind=None):
        self.id, self.status, self.message = rid, status, message
        # For a skip: "not_applicable" (the context does not use the feature)
        # or "not_run" (the run lacked an option, a token or an approval).
        self.skip_kind = (skip_kind or "not_run") if status == "skip" else None

    def as_dict(self):
        d = {"id": self.id, "status": self.status, "message": self.message}
        if self.skip_kind:
            d["skip_kind"] = self.skip_kind
        return d


class Skip(Exception):
    """Raised by a check whose preconditions are missing."""


class Recorder:
    """Collects findings for one check run."""

    STATUSES = ("pass", "fail", "warn", "skip", "manual")

    def __init__(self, reqs, check_name, version=DEFAULT_VERSION):
        self.reqs, self.check_name, self.findings = reqs, check_name, []
        self.version = version

    def _add(self, rid, status, message, skip_kind=None):
        if rid not in self.reqs:
            raise KeyError(f"{self.check_name} cites unknown requirement {rid}")
        if not self.reqs[rid].applies(self.version):
            return  # not part of the version this run is for
        if status == "fail" and self.reqs[rid].level == "SHOULD":
            status = "warn"
        self.findings.append(Finding(rid, status, message, skip_kind))

    def ok(self, rid, message=""):
        self._add(rid, "pass", message)

    def fail(self, rid, message):
        self._add(rid, "fail", message)

    def expect(self, rid, cond, message_if_false, message_if_true=""):
        (self.ok if cond else self.fail)(rid, message_if_true if cond else message_if_false)
        return cond

    def skip(self, rid, message):
        """The check could not run here: an option, a token or an approval was
        missing. SPEC 10.3 still wants it run elsewhere or checked by a person."""
        self._add(rid, "skip", message, "not_run")

    def na(self, rid, message):
        """The context does not use the feature, so the requirement does not apply."""
        self._add(rid, "skip", message, "not_applicable")


def self_check(reqs):
    """Coverage rules. Returns a list of problems."""
    problems = []
    cited = set()
    tools = set()
    for fn in CHECKS:
        for rid in fn.ids:
            if rid not in reqs:
                problems.append(f"{fn.__name__} cites unknown requirement {rid}")
            cited.add(rid)
        tools.update(fn.tools)
    for rid, r in reqs.items():
        if r.suite and rid not in cited:
            problems.append(f"{rid} is marked {r.check} in docs/conformance.md but no check cites it")
    for t in STANDARD_TOOLS:
        if t not in tools:
            problems.append(f"standard tool {t} has no check")
    return problems
