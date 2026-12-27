import unittest

from pydantic import ValidationError

from schemas.chat_schema import ChatRequest
from utils.upload_validation import validate_upload_counts


class UploadCountValidationTests(unittest.TestCase):
    def test_accepts_five_images(self):
        filenames = [f"image-{index}.jpg" for index in range(5)]

        self.assertIsNone(validate_upload_counts(filenames))

    def test_rejects_more_than_five_images(self):
        filenames = [f"image-{index}.png" for index in range(6)]

        with self.assertRaisesRegex(ValueError, "up to 5 images"):
            validate_upload_counts(filenames)

    def test_preserves_five_file_total_limit_for_mixed_attachments(self):
        filenames = [f"image-{index}.jpeg" for index in range(5)]
        filenames.append("document.pdf")

        with self.assertRaisesRegex(ValueError, "up to 5 files"):
            validate_upload_counts(filenames)

    def test_chat_request_rejects_more_than_five_attachments(self):
        with self.assertRaises(ValidationError):
            ChatRequest(
                thread_id="thread-id",
                message="Describe these images.",
                uploaded_file_ids=[1, 2, 3, 4, 5, 6],
            )


if __name__ == "__main__":
    unittest.main()
