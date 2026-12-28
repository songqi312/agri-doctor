"""数据库连接：SQLModel + PyMySQL（MySQL 本机）。"""

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlmodel import Session, SQLModel

from config import DB_HOST, DB_NAME, DB_PASSWORD, DB_PORT, DB_USER, DB_URL

# pool_pre_ping 避免长时间空闲后 MySQL 断连导致报错
engine = create_engine(DB_URL, echo=False, pool_pre_ping=True, future=True)

SessionLocal = sessionmaker(bind=engine, expire_on_commit=False, class_=Session)


def get_session():
    """FastAPI 依赖：每个请求一个 Session，结束后关闭。"""
    with SessionLocal() as session:
        yield session


def ensure_database() -> None:
    """连接 MySQL 服务并确保业务库存在（建库语句绕过库名连接）。"""
    import pymysql

    conn = pymysql.connect(
        host=DB_HOST,
        port=int(DB_PORT),
        user=DB_USER,
        password=DB_PASSWORD,
        charset="utf8mb4",
    )
    try:
        with conn.cursor() as cur:
            cur.execute(
                f"CREATE DATABASE IF NOT EXISTS `{DB_NAME}` "
                "DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci"
            )
        conn.commit()
    finally:
        conn.close()


def init_db() -> None:
    """创建所有 SQLModel 表（已存在则跳过）。"""
    ensure_database()
    # 导入 models 以注册表定义
    import models  # noqa: F401

    SQLModel.metadata.create_all(engine)
