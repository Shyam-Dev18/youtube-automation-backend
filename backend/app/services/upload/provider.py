from typing import Protocol

from app.services.upload.youtube_service import upload_video_to_youtube


class UploadProvider(Protocol):
    def upload(self, video_path: str, metadata: dict, privacy: str = "private") -> str:
        ...


class YouTubeUploadProvider:
    def upload(self, video_path: str, metadata: dict, privacy: str = "private") -> str:
        return upload_video_to_youtube(video_path, metadata, privacy=privacy)


def get_default_upload_provider() -> UploadProvider:
    return YouTubeUploadProvider()
