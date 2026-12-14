"""Load conversation + documents before an AG-UI analysis stream."""

from __future__ import annotations

from uuid import uuid4

from fastapi import HTTPException, status

from app.analysis import repository as conversation_repo
from app.analysis.memory import has_prior_analysis
from app.analysis.agui.context import AguiRunContext
from app.analysis.agui.parse import latest_user_text
from app.analysis.service import _title_from_question
from app.analysis.conversation_docs import attach_and_set_active
from app.core.api_read_cache import invalidate_conversations


async def prepare_new_ask(ctx: AguiRunContext) -> None:
    question = latest_user_text(ctx.input_data.messages)
    if not question:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="A user message is required",
        )
    ctx.question = question

    conversation = None
    if ctx.conversation_id:
        conversation = await conversation_repo.get_for_user(
            ctx.session,
            conversation_id=ctx.conversation_id,
            user_id=ctx.user.id,
        )
        if not conversation:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Conversation not found",
            )

    if conversation is None:
        ctx.created_new = True
        new_id = uuid4()
        conversation = await conversation_repo.create_conversation(
            ctx.session,
            conversation_id=new_id,
            user_id=ctx.user.id,
            document_id=ctx.primary.id,
            title=_title_from_question(question),
            thread_id=str(new_id),
        )
        await ctx.session.commit()

    await attach_and_set_active(
        ctx.session, conversation=conversation, docs=ctx.docs
    )
    # Fresh LangGraph thread per ask so prior checkpoint channels cannot leak
    # (HITL resume keeps the same thread via prepare_resume).
    if not ctx.created_new:
        conversation.thread_id = str(uuid4())
        ctx.session.add(conversation)
        invalidate_conversations(
            conversation.user_id, conversation_id=conversation.id
        )
    await ctx.session.commit()
    await conversation_repo.add_message(
        ctx.session,
        conversation=conversation,
        role="user",
        content=question,
        meta={
            "document_ids": ctx.document_ids,
            "filenames": ctx.filenames,
        },
    )
    await ctx.session.commit()
    ctx.conversation = conversation
    ctx.asked_questions = await conversation_repo.list_asked_questions(
        ctx.session, conversation_id=conversation.id
    )
    ctx.include_data_handling = not await has_prior_analysis(
        ctx.session,
        conversation_id=conversation.id,
        exclude_question=question,
    )
    ctx.thread_id = conversation.thread_id


async def prepare_resume(ctx: AguiRunContext) -> None:
    if not ctx.conversation_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="conversation_id is required to resume an interrupted run",
        )
    conversation = await conversation_repo.get_for_user(
        ctx.session,
        conversation_id=ctx.conversation_id,
        user_id=ctx.user.id,
    )
    if not conversation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Conversation not found",
        )
    ctx.conversation = conversation
    ctx.thread_id = conversation.thread_id
    ctx.question = latest_user_text(ctx.input_data.messages) or ""
    ctx.asked_questions = await conversation_repo.list_asked_questions(
        ctx.session, conversation_id=conversation.id
    )
    ctx.include_data_handling = not await has_prior_analysis(
        ctx.session,
        conversation_id=conversation.id,
        exclude_question=ctx.question,
    )
    ctx.created_new = False
