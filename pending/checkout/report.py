from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class CheckoutReport:
    """Outcome of one `IndexCheckout.checkout` call.

    All path fields are index keys (source-side), never prefixed targets.
    """

    written:              tuple[str, ...] = ()
    overwritten:          tuple[str, ...] = ()
    skipped_exists:       tuple[str, ...] = ()
    skipped_not_in_index: tuple[str, ...] = ()

