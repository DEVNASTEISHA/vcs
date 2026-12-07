from typing import Protocol


class RefLookup(Protocol):
    def resolve(self, name: str) -> str | None: ...


