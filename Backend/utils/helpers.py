import uuid


def validate_thread_id(thread_id):

    try:
        return str(uuid.UUID(str(thread_id)))

    except ValueError:
        raise ValueError("Invalid conversation ID.")