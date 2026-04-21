from fastapi import APIRouter, Depends, HTTPException, status, Request, Body
from sqlalchemy.orm import Session
from typing import List, Optional, Any
from app.models.database import get_db
from app.models.models import User
from app.models.audit_log import AuditLog
from app.schemas.schemas import UserCreate, User as UserSchema, UserUpdate, PasswordChange
from app.routers.auth import get_current_user
from app.core.security import get_password_hash, verify_password
from pydantic import BaseModel
import json
import os
from pathlib import Path

router = APIRouter(prefix="/admin", tags=["管理员"])


class PasswordResetRequest(BaseModel):
    new_password: str


class DirectoryEntry(BaseModel):
    path: str
    name: str
    type: str  # "quick" or "source"


class DirectoryListResponse(BaseModel):
    directories: List[DirectoryEntry]


def require_admin(current_user: User = Depends(get_current_user)):
    """验证是否为管理员"""
    if not current_user.is_admin:
        raise HTTPException(status_code=403, detail="需要管理员权限")
    return current_user


def log_audit(db: Session, operator: User, action: str, target_user: Optional[User] = None, details: Optional[dict] = None):
    """记录审计日志"""
    log = AuditLog(
        operator_id=operator.id,
        action=action,
        target_user_id=target_user.id if target_user else None,
        target_username=target_user.username if target_user else None,
        details=json.dumps(details) if details else None,
    )
    db.add(log)
    db.commit()


@router.get("/directories", response_model=DirectoryListResponse)
def list_knowledge_directories(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin),
):
    """获取可授权的文档列表（仅管理员）"""
    base_dirs = [
        ("quick", Path("G:/AI/Project/PolyQAv3/v3/data/quick")),
        ("source", Path("G:/AI/Project/PolyQAv3/v3/data/source")),
    ]

    result = []
    for entry_type, base_dir in base_dirs:
        if base_dir.exists():
            try:
                for item in sorted(base_dir.iterdir(), key=lambda current: current.name):
                    if item.is_file() and item.name.lower() != "index.txt":
                        result.append(DirectoryEntry(
                            path=str(item),
                            name=item.name,
                            type=entry_type
                        ))
            except PermissionError:
                pass

    return DirectoryListResponse(directories=result)


@router.post("/users", response_model=UserSchema)
def create_user(
    user_data: UserCreate,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    """管理员创建新用户"""
    try:
        # 检查用户是否已存在
        existing = db.query(User).filter(User.username == user_data.username).first()
        if existing:
            raise HTTPException(status_code=400, detail="用户名已存在")

        # 密码强度校验
        if len(user_data.password) < 6:
            raise HTTPException(status_code=400, detail="密码长度至少为 6 位")

        # 创建用户
        user = User(
            username=user_data.username,
            display_name=user_data.display_name,
            password_hash=get_password_hash(user_data.password),
            is_admin=user_data.is_admin,
            allowed_dirs=json.dumps(user_data.allowed_dirs) if user_data.allowed_dirs else None,
        )
        db.add(user)
        db.commit()
        db.refresh(user)

        # 记录审计日志
        log_audit(db, admin, "create_user", user, {
            "display_name": user_data.display_name,
            "is_admin": user_data.is_admin,
            "allowed_dirs": user_data.allowed_dirs
        })

        return user
    except HTTPException:
        db.rollback()
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"创建失败：{str(e)}")


@router.get("/users", response_model=List[UserSchema])
def list_users(
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    """管理员查看所有用户"""
    users = db.query(User).order_by(User.created_at.desc()).all()
    return users


@router.put("/users/{user_id}", response_model=UserSchema)
def update_user(
    user_id: int,
    update_data: UserUpdate,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    """管理员更新用户信息（权限、状态）"""
    try:
        user = db.query(User).filter(User.id == user_id).first()
        if not user:
            raise HTTPException(status_code=404, detail="用户不存在")

        # 记录变更内容
        changes = {}
        if update_data.display_name is not None and user.display_name != update_data.display_name:
            changes["display_name"] = {"old": user.display_name, "new": update_data.display_name}
            user.display_name = update_data.display_name
        if update_data.is_admin is not None and user.is_admin != update_data.is_admin:
            changes["is_admin"] = {"old": user.is_admin, "new": update_data.is_admin}
            user.is_admin = update_data.is_admin
        if update_data.allowed_dirs is not None:
            old_dirs = json.loads(user.allowed_dirs) if user.allowed_dirs else None
            changes["allowed_dirs"] = {"old": old_dirs, "new": update_data.allowed_dirs}
            user.allowed_dirs = json.dumps(update_data.allowed_dirs) if update_data.allowed_dirs else None
        if update_data.is_active is not None and user.is_active != update_data.is_active:
            changes["is_active"] = {"old": user.is_active, "new": update_data.is_active}
            user.is_active = update_data.is_active

        db.add(user)
        db.commit()
        db.refresh(user)

        # 记录审计日志
        if changes:  # 只有在实际变更时才记录
            log_audit(db, admin, "update_permissions", user, {"changes": changes})

        return user
    except HTTPException:
        db.rollback()
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"更新失败：{str(e)}")


@router.delete("/users/{user_id}")
def delete_user(
    user_id: int,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    """管理员删除用户"""
    try:
        user = db.query(User).filter(User.id == user_id).first()
        if not user:
            raise HTTPException(status_code=404, detail="用户不存在")

        # 不能删除管理员自己
        if user.id == admin.id:
            raise HTTPException(status_code=400, detail="不能删除自己的账号")

        # 删除用户相关的会话和消息
        from app.models.models import Session as SessionModel, Message
        sessions = db.query(SessionModel).filter(SessionModel.user_id == user_id).all()
        for session in sessions:
            db.query(Message).filter(Message.session_id == session.id).delete()
            db.delete(session)

        db.delete(user)
        db.commit()

        # 记录审计日志
        log_audit(db, admin, "delete_user", user, {"deleted_user_id": user_id})

        return {"message": "删除成功"}
    except HTTPException:
        db.rollback()
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"删除失败：{str(e)}")


@router.post("/users/{user_id}/reset-password")
def reset_user_password(
    user_id: int,
    password_data: PasswordResetRequest,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    """管理员重置用户密码（通过 body 传递密码）"""
    try:
        user = db.query(User).filter(User.id == user_id).first()
        if not user:
            raise HTTPException(status_code=404, detail="用户不存在")

        if len(password_data.new_password) < 6:
            raise HTTPException(status_code=400, detail="密码长度至少为 6 位")

        user.password_hash = get_password_hash(password_data.new_password)
        db.add(user)
        db.commit()

        # 记录审计日志
        log_audit(db, admin, "reset_password", user, {"password_changed": True})

        return {"message": "密码重置成功"}
    except HTTPException:
        db.rollback()
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"重置失败：{str(e)}")


@router.get("/audit-logs", response_model=List[dict])
def list_audit_logs(
    limit: int = 100,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    """管理员查看审计日志"""
    logs = db.query(AuditLog).order_by(AuditLog.created_at.desc()).limit(limit).all()
    return [
        {
            "id": log.id,
            "operator_id": log.operator_id,
            "action": log.action,
            "target_user_id": log.target_user_id,
            "target_username": log.target_username,
            "details": log.details,
            "ip_address": log.ip_address,
            "created_at": log.created_at.isoformat() if log.created_at else None,
        }
        for log in logs
    ]
