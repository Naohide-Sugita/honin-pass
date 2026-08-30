"""同意の入出力スキーマ。"""

from pydantic import BaseModel, Field

from app.models.enums import AttributeCode


class ConsentCreate(BaseModel):
    """ユーザーの同意 / 不同意。

    accepted=false のときは attributes を見ない（個人情報につながる操作をしない）。
    """

    accepted: bool
    attributes: list[AttributeCode] = Field(default_factory=list)


class ConsentResult(BaseModel):
    session_status: str
    accepted: bool
    attributes: list[str]
