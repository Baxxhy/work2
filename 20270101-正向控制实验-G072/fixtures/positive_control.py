"""Deterministic G072 positive-control fixture; run inside the exact Hatch testbed."""
import sys
sys.path.insert(0, "/testbed")

from hatch.project.config import BuildConfig, BuildTargetConfig

EXPECTED = "pc-global-default"


def make_case():
    obj = object.__new__(BuildTargetConfig)
    global_config = BuildConfig({"directory": EXPECTED})
    return {"args": (obj, "wheel", {}, global_config), "kwargs": {}}


def draft_only(init):
    case = make_case()
    result = init(*case["args"], **case["kwargs"])
    assert result is None
    return case["args"][0]


def wrong_global_default_init(self, name, config, global_config):
    # Controlled fault: ignore the supplied global_config and store a fresh default.
    self._BuildTargetConfig__name = name
    self._BuildTargetConfig__config = config
    self._BuildTargetConfig__global_config = BuildConfig({})


def main():
    gold_obj = draft_only(BuildTargetConfig.__init__)
    mutant_obj = draft_only(wrong_global_default_init)

    # The frozen A assertion (no exception + None return) accepts both.
    assert gold_obj.directory == EXPECTED
    assert mutant_obj.directory != EXPECTED

    print({
        "status": "PASS",
        "draft_accepts_gold": True,
        "draft_accepts_mutant": True,
        "gold_directory": gold_obj.directory,
        "mutant_directory": mutant_obj.directory,
        "expected_directory": EXPECTED,
    })


if __name__ == "__main__":
    main()
