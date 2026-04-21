"""
审计日志模型
记录管理员的敏感操作
"""
from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Text
from datetime import datetime
from .database import Base


class AuditLog(Base):
    """审计日志表"""
    __tablename__ = "audit_logs"

    id = Column(Integer, primary_key=True, index=True)
    operator_id = Column(Integer, ForeignKey("users.id"), nullable=False)  # 操作人
    action = Column(String(50), nullable=False)  # 操作类型：create_user, delete_user, reset_password, update_permissions
    target_user_id = Column(Integer, ForeignKey("users.id"), nullable=True)  # 目标用户 ID
    target_username = Column(String(50), nullable=True)  # 目标用户名（冗余存储，防止用户被删后无法追溯）
    details = Column(Text, nullable=True)  # 操作详情（JSON 格式）
    ip_address = Column(String(50), nullable=True)  # 操作 IP
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    def __repr__(self):
        return f"<AuditLog(id={self.id}, operator_id={self.operator_id}, action={self.action})>"
