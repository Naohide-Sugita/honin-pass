"""サービス層の業務例外。ルーターで HTTP ステータスへ変換する。"""


class ServiceError(Exception):
    """業務ルール違反の基底。"""


class StoreNotFound(ServiceError):
    def __init__(self, store_id: object) -> None:
        super().__init__(f"store not found: {store_id}")


class SessionNotFound(ServiceError):
    def __init__(self, token_or_id: object) -> None:
        super().__init__(f"registration session not found: {token_or_id}")


class SessionExpired(ServiceError):
    """有効期限切れのセッションに対する操作。"""


class SessionConflict(ServiceError):
    """完了済み・取消済みなど、現在の状態では許可されない操作。"""


class ConsentInvalid(ServiceError):
    """同意内容が不正（要求外の属性、空の属性など）。"""


class VerificationNotFound(ServiceError):
    def __init__(self, verification_id: object) -> None:
        super().__init__(f"identity verification not found: {verification_id}")
