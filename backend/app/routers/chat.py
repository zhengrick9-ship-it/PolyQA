from fastapi import APIRouter, Depends, HTTPException, Body
from sqlalchemy.orm import Session
from typing import List, Optional
import json
from app.models.database import get_db
from app.models.models import Session as SessionModel, Message, User
from app.schemas.schemas import (
    Session, SessionWithMessages,
    Message as MessageSchema, MessageCreate,
    ChatRequest, ChatResponse, SessionCreateRequest
)
from app.routers.auth import get_current_user
from app.services.agent_service import agent_service
from datetime import datetime

router = APIRouter(prefix="/chat", tags=["聊天"])

# 输入长度限制
MAX_MESSAGE_LENGTH = 10000  # 单条消息最大 10000 字符
MAX_SESSION_TITLE_LENGTH = 200


@router.post("/sessions", response_model=Session)
def create_session(
    title: Optional[str] = "新会话",
    session_data: Optional[SessionCreateRequest] = Body(default=None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    session_title = (session_data.title if session_data and session_data.title else title) or "新会话"
    # 直接使用当前登录用户的 ID
    session = SessionModel(user_id=current_user.id, title=session_title)
    db.add(session)
    db.commit()
    db.refresh(session)
    return session


@router.get("/sessions", response_model=List[Session])
def list_sessions(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    # 直接使用当前登录用户的 ID，不再接受前端传来的 user_id
    sessions = db.query(SessionModel).filter(SessionModel.user_id == current_user.id)\
        .order_by(SessionModel.updated_at.desc()).all()
    return sessions


@router.get("/sessions/{session_id}", response_model=SessionWithMessages)
def get_session(
    session_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    session = db.query(SessionModel).filter(SessionModel.id == session_id).first()
    if not session:
        raise HTTPException(status_code=404, detail="会话不存在")
    if session.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="无权查看该会话")

    return session


@router.delete("/sessions/{session_id}")
def delete_session(
    session_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    session = db.query(SessionModel).filter(SessionModel.id == session_id).first()
    if not session:
        raise HTTPException(status_code=404, detail="会话不存在")
    if session.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="无权删除该会话")

    # 删除该会话下的所有消息
    db.query(Message).filter(Message.session_id == session_id).delete()
    # 删除会话
    db.delete(session)
    db.commit()
    return {"message": "删除成功"}


@router.post("/messages", response_model=MessageSchema)
def create_message(
    message_data: MessageCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    # 验证会话归属
    session = db.query(SessionModel).filter(SessionModel.id == message_data.session_id).first()
    if not session:
        raise HTTPException(status_code=404, detail="会话不存在")
    if session.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="无权操作该会话")

    # 输入长度限制
    if len(message_data.content) > MAX_MESSAGE_LENGTH:
        raise HTTPException(status_code=400, detail=f"消息内容过长，最大长度为{MAX_MESSAGE_LENGTH}")

    message = Message(**message_data.dict())
    db.add(message)
    db.commit()
    db.refresh(message)
    return message


@router.post("/send", response_model=ChatResponse)
def send_message(
    request: ChatRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    # 验证会话归属
    session = db.query(SessionModel).filter(SessionModel.id == request.session_id).first()
    if not session:
        raise HTTPException(status_code=404, detail="会话不存在")
    if session.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="无权操作该会话")

    # 输入长度限制
    if len(request.message) > MAX_MESSAGE_LENGTH:
        raise HTTPException(status_code=400, detail=f"消息内容过长，最大长度为{MAX_MESSAGE_LENGTH}")

    # 保留最近几轮上下文，支持追问；知识检索仍由 Agent 直接读取文档完成
    message_history = db.query(Message).filter(
        Message.session_id == request.session_id
    ).order_by(Message.created_at.desc()).limit(6).all()

    session_context = [
        {"role": m.role, "content": m.content}
        for m in reversed(message_history)
    ]

    # 调用本地 Agent
    from app.core.config import settings
    try:
        agent_response = agent_service.query(
            question=request.message,
            user_info={
                "username": current_user.username,
                "display_name": current_user.display_name,
                "id": current_user.id
            },
            session_context=session_context,
            knowledge_dir=settings.KNOWLEDGE_BASE_DIR
        )
    except Exception as e:
        # Agent 调用失败，记录错误但不影响用户消息保存
        print(f"[Agent 调用失败] {type(e).__name__}: {str(e)}")
        agent_response = {
            "answer": "抱歉，当前处理失败，请稍后重试。",
            "source_files": [],
            "confidence": "low"
        }

    # 保存用户消息和 Agent 回复（使用单个事务，确保数据一致性）
    try:
        # 保存用户消息
        user_message = Message(
            session_id=request.session_id,
            role="user",
            content=request.message[:MAX_MESSAGE_LENGTH]
        )
        db.add(user_message)
        db.flush()  # 获取 user_message.id 但不提交

        # 保存 Agent 回复
        source_files_list = agent_response.get("source_files", [])
        # 数据库存储 JSON 字符串（空列表也转储为 "[]"）
        source_files_json = json.dumps(source_files_list, ensure_ascii=False)
        assistant_message = Message(
            session_id=request.session_id,
            role="assistant",
            content=agent_response.get("answer", "抱歉，处理失败"),
            source_files=source_files_json
        )
        db.add(assistant_message)
        db.flush()

        # 如果是第一条消息，更新会话标题为消息内容前 30 字符
        message_count = db.query(Message).filter(Message.session_id == request.session_id).count()
        if message_count == 1 and session.title == "新会话":
            session.title = request.message[:30]
            db.add(session)

        # 更新会话时间
        session.updated_at = datetime.utcnow()
        db.add(session)

        # 一次性提交所有更改
        db.commit()

        # 刷新获取自增 ID
        db.refresh(user_message)
        db.refresh(assistant_message)
        db.refresh(session)

    except Exception as e:
        print(f"[保存消息失败] {type(e).__name__}: {str(e)}")
        db.rollback()
        raise HTTPException(status_code=500, detail="消息保存失败")

    return ChatResponse(message=assistant_message, session=session)
