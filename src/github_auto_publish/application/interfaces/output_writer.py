from abc import ABC, abstractmethod


class IOutputWriter(ABC):
    """Port for writing key-value outputs to GitHub Actions."""

    @abstractmethod
    def write_output(self, name: str, value: str) -> None:
        """Append a named output value to the CI output sink.

        Args:
            name: Output key name.
            value: Output string value.
        """
        raise NotImplementedError
