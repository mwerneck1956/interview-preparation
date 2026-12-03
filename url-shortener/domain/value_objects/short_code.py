from pydantic import ConfigDict, RootModel


class ShortCode(RootModel[str]):
    model_config = ConfigDict(frozen=True)

    def __str__(self) -> str:
        return self.root
