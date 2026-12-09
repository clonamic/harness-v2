"""도메인 오류. 명령줄과 API가 이 종류를 보고 종료 코드와 상태 코드를 정한다."""


class GoganError(Exception):
    """사용자에게 그대로 보여 줘도 되는 오류."""

    status = 400


class ValidationError(GoganError):
    """입력이 규칙에 맞지 않는다."""


class NotFound(GoganError):
    """찾는 것이 없다."""

    status = 404


class Duplicate(GoganError):
    """이미 있다."""

    status = 409


class InsufficientStock(GoganError):
    """재고가 모자란다."""

    status = 409

    def __init__(self, sku, wanted, available):
        super().__init__(f"재고가 모자란다: {sku} (요청 {wanted}, 재고 {available})")
        self.sku = sku
        self.wanted = wanted
        self.available = available


class ArchivedItem(GoganError):
    """보관한 품목에는 입출고를 적지 않는다."""

    status = 409
