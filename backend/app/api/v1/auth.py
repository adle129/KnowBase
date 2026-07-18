"""
认证 API。

/login  /refresh  /logout  /me
"""

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.dependencies import get_current_user, get_db_session
from app.schemas.auth import (
    LoginRequest,
    RefreshRequest,
    TokenResponse,
    UserInfo,
)
from app.schemas.common import APIResponse
from app.services.auth_service import (
    authenticate_user,
    token_service,
)

router = APIRouter(tags=["auth"])


@router.post("/login", response_model=APIResponse[TokenResponse])
async def login(
    req: LoginRequest,
    db: AsyncSession = Depends(get_db_session),
):
    """用户登录。

    验证用户名和密码，返回 Access Token 和 Refresh Token。
    Access Token 有效期 30 分钟，Refresh Token 有效期 7 天。

    - **code=0**: 登录成功
    - **code=4001**: 用户名或密码错误
    - **code=4003**: 账号已被禁用
    """
    user = await authenticate_user(db, req.username, req.password)
    if not user:
        return APIResponse.fail(4001, "用户名或密码错误")

    access_token, refresh_token = token_service.create_tokens(
        str(user.id), user.username, user.role
    )

    return APIResponse.ok(
        TokenResponse(
            access_token=access_token,
            refresh_token=refresh_token,
        )
    )


@router.post("/refresh", response_model=APIResponse[TokenResponse])
async def refresh_token(req: RefreshRequest):
    """刷新 Access Token。

    使用 Refresh Token 换取新的 Access Token 和 Refresh Token。
    旧 Refresh Token 将被废弃（新签发一套 Token）。

    - **code=0**: 刷新成功
    - **code=4001**: Refresh Token 无效或过期
    """
    try:
        payload = token_service.decode_token(req.refresh_token)
    except Exception:
        return APIResponse.fail(4001, "Token 无效或已过期")

    if payload.get("type") != "refresh":
        return APIResponse.fail(4001, "Token 类型错误，请使用 Refresh Token")

    user_id = payload.get("sub")
    username = payload.get("username", "")
    role = payload.get("role", "user")

    # 签发新 Token 对
    access_token, refresh_token = token_service.create_tokens(
        user_id, username, role
    )

    return APIResponse.ok(
        TokenResponse(
            access_token=access_token,
            refresh_token=refresh_token,
        )
    )


@router.post("/logout", response_model=APIResponse)
async def logout(
    current_user: dict = Depends(get_current_user),
):
    """登出。

    后续模块将通过 Redis 将当前 Refresh Token 加入黑名单。
    当前版本仅标记登出操作成功。
    """
    # TODO: 模块⑧完成后，将 Refresh Token 加入 Redis 黑名单
    return APIResponse.ok(message="登出成功")


@router.get("/me", response_model=APIResponse[UserInfo])
async def get_me(
    db: AsyncSession = Depends(get_db_session),
    current_user: dict = Depends(get_current_user),
):
    """获取当前登录用户信息。

    从 JWT Token 中解析用户 ID，查询数据库返回完整用户信息。

    - **code=0**: 成功
    - **code=4001**: 未登录或 Token 过期
    """
    from app.services.auth_service import get_user_by_id

    user = await get_user_by_id(db, current_user["sub"])
    if not user:
        return APIResponse.fail(4001, "用户不存在或已被删除")

    return APIResponse.ok(
        UserInfo(
            id=str(user.id),
            username=user.username,
            email=user.email,
            display_name=user.display_name,
            role=user.role,
            is_active=user.is_active,
        )
    )
