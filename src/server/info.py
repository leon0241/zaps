class Player:
    def __init__(self, name: str) -> None:
        self.name: str = name
        self.counter: int = 0

    def get_name(self) -> str:
        return self.name

    def get_zaps(self) -> int:
        return self.counter
