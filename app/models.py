"""SQLModel 数据表定义：问诊记录、诊断记录、农资价格、病害知识库。

时间字段使用 NaiveDatetime 存本地时间，避免新版 sqlmodel 对无时区时间的校验报错。
"""

from datetime import datetime
from typing import Optional

from sqlalchemy import Column, Text
from sqlmodel import Field, SQLModel
from sqlmodel.main import NaiveDatetime


class Consult(SQLModel, table=True):
    """农户问诊记录（一次提问/一次上传图片问诊一条）。"""

    consult_id: Optional[int] = Field(default=None, primary_key=True)
    farmer_name: Optional[str] = Field(default=None, max_length=50)
    crop: Optional[str] = Field(default=None, max_length=50)
    question: str = Field(sa_column=Column(Text))
    image_url: Optional[str] = Field(default=None, sa_column=Column(Text))
    reply: Optional[str] = Field(default=None, sa_column=Column(Text))
    # pending / answered / diagnosed
    status: str = Field(default="pending", max_length=20)
    created_at: Optional[NaiveDatetime] = Field(default_factory=lambda: datetime.now())

    __tablename__ = "consult"


class Diagnosis(SQLModel, table=True):
    """病害诊断记录（由识图问诊或文本问诊沉淀）。"""

    diagnosis_id: Optional[int] = Field(default=None, primary_key=True)
    consult_id: Optional[int] = Field(default=None, foreign_key="consult.consult_id")
    disease_name: Optional[str] = Field(default=None, max_length=100)
    crop: Optional[str] = Field(default=None, max_length=50)
    symptoms: Optional[str] = Field(default=None, sa_column=Column(Text))
    diagnosis: Optional[str] = Field(default=None, sa_column=Column(Text))
    treatment: Optional[str] = Field(default=None, sa_column=Column(Text))
    image_url: Optional[str] = Field(default=None, sa_column=Column(Text))
    confidence: Optional[str] = Field(default=None, max_length=50)
    created_at: Optional[NaiveDatetime] = Field(default_factory=lambda: datetime.now())

    __tablename__ = "diagnosis"


class AgriPrice(SQLModel, table=True):
    """农资价格表（农药/化肥/种子/农具参考价，供 Function Calling 查询）。"""

    price_id: Optional[int] = Field(default=None, primary_key=True)
    category: str = Field(max_length=30)
    name: str
    spec: Optional[str] = Field(default=None, sa_column=Column(Text))
    price: Optional[float] = None
    unit: Optional[str] = Field(default=None, max_length=20)
    region: Optional[str] = Field(default=None, max_length=50)
    updated_at: Optional[NaiveDatetime] = Field(default_factory=lambda: datetime.now())

    __tablename__ = "agri_price"


class Knowledge(SQLModel, table=True):
    """病害知识库（RAG 检索语料，按关键词匹配后注入模型上下文）。"""

    knowledge_id: Optional[int] = Field(default=None, primary_key=True)
    disease_name: str
    crop: Optional[str] = Field(default=None, max_length=50)
    symptoms: Optional[str] = Field(default=None, sa_column=Column(Text))
    cause: Optional[str] = Field(default=None, sa_column=Column(Text))
    prevention: Optional[str] = Field(default=None, sa_column=Column(Text))
    keywords: Optional[str] = Field(default=None, sa_column=Column(Text))

    __tablename__ = "knowledge"
