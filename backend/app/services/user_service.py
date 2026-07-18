"""
用户管理服务。

提供用户 CRUD 业务逻辑和密码重置功能。
"""

from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.exceptions import ConflictError, NotFoundError
from app.models.user import User
from app.schemas.user import UserCreateRequest, UserUpdateRequest
from app.services.auth_service import hash_password


async def create_user(db: AsyncSession, req: UserCreateRequest) -> User:
    """创建新用户。

    Args:
        db: 数据库会话
        req: 创建用户请求

    Returns:
        创建成功的 User 对象

    Raises:
        ConflictError: 用户名已存在
    """
    # 检查用户名唯一性
    stmt = select(User).where(User.username == req.username)
    result = await db.execute(stmt)
    existing = result.scalar_one_or_none()
    if existing:
        raise ConflictError(f"用户名 '{req.username}' 已存在")

    user = User(
        username=req.username,
        password_hash=hash_password(req.password),
        email=req.email,
        display_name=req.display_name,
        role=req.role,
    )
    db.add(user)
    await db.flush()
    await db.refresh(user)
    return user


async def list_users(
    db: AsyncSession,
    page: int = 1,
    page_size: int = 20,
    keyword: str | None = None,
    role: str | None = None,
) -> tuple[list[User], int]:
    """分页查询用户列表。

    Args:
        db: 数据库会话
        page: 页码
        page_size: 每页记录数
        keyword: 搜索关键词（匹配用户名或显示名）
        role: 角色筛选

    Returns:
        (用户列表, 总数)
    """
    stmt = select(User)
    count_stmt = select(func.count(User.id))

    # 搜索过滤
    if keyword:
        pattern = f"%{keyword}%"
        stmt = stmt.where(
            (User.username.ilike(pattern)) | (User.display_name.ilike(pattern))
        )
        count_stmt = count_stmt.where(
            (User.username.ilike(pattern)) | (User.display_name.ilike(pattern))
        )

    # 角色过滤
    if role:
        stmt = stmt.where(User.role == role)
        count_stmt = count_stmt.where(User.role == role)

    # 计数
    count_result = await db.execute(count_stmt)
    total = count_result.scalar() or 0

    # 分页
    offset = (page - 1) * page_size
    stmt = stmt.order_by(User.created_at.desc()).offset(offset).limit(page_size)
    result = await db.execute(stmt)
    users = list(result.scalars().all())

    return users, total


async def get_user(db: AsyncSession, user_id: str) -> User:
    """按 ID 获取用户详情。

    Args:
        db: 数据库会话
        user_id: 用户 ID

    Returns:
        User 对象

    Raises:
        NotFoundError: 用户不存在
    """
    stmt = select(User).where(User.id == user_id)
    result = await db.execute(stmt)
    user = result.scalar_one_or_none()
    if not user:
        raise NotFoundError(f"用户不存在: {user_id}")
    return user


async def update_user(
    db: AsyncSession, user_id: str, req: UserUpdateRequest
) -> User:
    """更新用户信息。

    Args:
        db: 数据库会话
        user_id: 用户 ID
        req: 更新请求

    Returns:
        更新后的 User 对象

    Raises:
        NotFoundError: 用户不存在
    """
    user = await get_user(db, user_id)

    update_data = {}
    if req.email is not None:
        update_data["email"] = req.email
    if req.display_name is not None:
        update_data["display_name"] = req.display_name
    if req.role is not None:
        update_data["role"] = req.role
    if req.is_active is not None:
        update_data["is_active"] = req.is_active

    if update_data:
        stmt = update(User).where(User.id == user_id).values(**update_data)
        await db.execute(stmt)
        await db.flush()
        await db.refresh(user)

    return user


async def delete_user(db: AsyncSession, user_id: str) -> None:
    """删除用户。

    Args:
        db: 数据库会话
        user_id: 用户 ID

    Raises:
        NotFoundError: 用户不存在
    """
    user = await get_user(db, user_id)
    await db.delete(user)
    await db.flush()


async def reset_password(
    db: AsyncSession, user_id: str, new_password: str
) -> None:
    """重置用户密码。

    Args:
        db: 数据库会话
        user_id: 用户 ID
        new_password: 新密码

    Raises:
        NotFoundError: 用户不存在
    """
    user = await get_user(db, user_id)
    new_hash = hash_password(new_password)
    stmt = update(User).where(User.id == user_id).values(password_hash=new_hash)
    await db.execute(stmt)
    await db.flush()
