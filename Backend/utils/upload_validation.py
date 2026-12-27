from pathlib import Path


MAX_FILES_PER_MESSAGE = 5
MAX_IMAGES_PER_MESSAGE = 5
IMAGE_EXTENSIONS = frozenset({".png", ".jpg", ".jpeg"})


def validate_upload_counts(filenames):
    filenames = list(filenames)
    image_count = sum(
        Path(filename).suffix.lower() in IMAGE_EXTENSIONS
        for filename in filenames
    )

    if image_count > MAX_IMAGES_PER_MESSAGE:
        raise ValueError(
            f"You can attach up to {MAX_IMAGES_PER_MESSAGE} images per message."
        )
    if len(filenames) > MAX_FILES_PER_MESSAGE:
        raise ValueError(
            f"You can attach up to {MAX_FILES_PER_MESSAGE} files per message."
        )
