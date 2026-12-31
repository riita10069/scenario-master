"""Process exit codes of `python -m src` (contract: Gates / publish)."""
from enum import IntEnum


class ExitCode(IntEnum):
    OK = 0                # every gate passed
    GATE_REJECTED = 1     # some concretes rejected; the AI self-corrects
    NEEDS_HUMAN = 2       # policy violation (narrowing, cover-metric change, attempt cap, gates/testcase edited)
    INPUT_ERROR = 3       # malformed input; not counted as an attempt
    DISAGREEMENT = 4      # L3/L5 disagreement; human escalation
    CREDENTIAL_STALE = 5  # publish token probe returned 401; nothing written


OK = ExitCode.OK
GATE_REJECTED = ExitCode.GATE_REJECTED
NEEDS_HUMAN = ExitCode.NEEDS_HUMAN
INPUT_ERROR = ExitCode.INPUT_ERROR
DISAGREEMENT = ExitCode.DISAGREEMENT
CREDENTIAL_STALE = ExitCode.CREDENTIAL_STALE
