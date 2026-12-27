from database.models import Conversation, Message


def create_thread(db, thread_id, user_id):
    thread = Conversation(
        thread_id=str(thread_id),
        user_id=user_id,
    )
    db.add(thread)
    db.commit()
    db.refresh(thread)
    return thread


def get_all_threads(db, user_id):
    return (
        db.query(Conversation)
        .filter(Conversation.user_id == user_id)
        .order_by(Conversation.updated_at.desc())
        .all()
    )


def update_thread_title(db, thread_id, title, user_id):
    thread = (
        db.query(Conversation)
        .filter(
            Conversation.thread_id == str(thread_id),
            Conversation.user_id == user_id,
        )
        .first()
    )
    if not thread:
        return False

    thread.title = title
    db.commit()
    return True


def delete_thread(db, thread_id, user_id):
    thread = (
        db.query(Conversation)
        .filter(
            Conversation.thread_id == str(thread_id),
            Conversation.user_id == user_id,
        )
        .first()
    )
    if not thread:
        return False

    db.delete(thread)
    db.commit()
    return True


def save_message(db, thread_id, role, content):
    message = Message(
        thread_id=str(thread_id),
        role=role,
        content=content,
    )
    db.add(message)
    db.commit()
    db.refresh(message)
    return message


def get_messages(db, thread_id, user_id):
    thread = (
        db.query(Conversation)
        .filter(
            Conversation.thread_id == str(thread_id),
            Conversation.user_id == user_id,
        )
        .first()
    )
    if not thread:
        return None

    return (
        db.query(Message)
        .filter(Message.thread_id == str(thread_id))
        .order_by(Message.created_at)
        .all()
    )