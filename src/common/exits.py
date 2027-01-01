"""Process exit codes of `python -m src` (contract: stages / publish)."""
from enum import IntEnum


class ExitCode(IntEnum):
    OK = 0                # stage done (run/evaluate: awaiting the AI's next file; finalize: publishable)
    GATE_REJECTED = 1     # a generic gate rejected or too few meaningful concretes; the AI revises the DSL
    NEEDS_HUMAN = 2       # policy violation (narrowing, cover-metric change, attempt cap, gates/testcase edited)
    INPUT_ERROR = 3       # malformed input or AI file; fix it and rerun the stage (not counted as an attempt)
    AI_ESCALATED = 4      # the AI judged its own verdict uncertain (needs_human / low confidence)
    CREDENTIAL_STALE = 5  # publish token probe returned 401; nothing written


OK = ExitCode.OK
GATE_REJECTED = ExitCode.GATE_REJECTED
NEEDS_HUMAN = ExitCode.NEEDS_HUMAN
INPUT_ERROR = ExitCode.INPUT_ERROR
AI_ESCALATED = ExitCode.AI_ESCALATED
CREDENTIAL_STALE = ExitCode.CREDENTIAL_STALE
