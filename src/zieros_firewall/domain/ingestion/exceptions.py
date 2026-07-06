from zieros_firewall.domain.shared.exceptions import DomainError


class UnsupportedFileTypeError(DomainError):
    def __init__(self, file_type: str) -> None:
        super().__init__(f"Unsupported file type: {file_type}")


class FileTooLargeError(DomainError):
    def __init__(self, size: int, max_size: int) -> None:
        super().__init__(f"File size {size} exceeds maximum {max_size}")


class InvalidFileError(DomainError):
    pass
