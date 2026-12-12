"""In-memory fakes of the ports, for unit tests."""


class FakeProbe:
    def __init__(self, name: str, healthy: bool = True, raises: bool = False) -> None:
        self.name = name
        self._healthy = healthy
        self._raises = raises

    async def is_healthy(self) -> bool:
        if self._raises:
            raise RuntimeError("boom")
        return self._healthy
