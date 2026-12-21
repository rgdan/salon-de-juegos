from typing import Any

from django.db.models import F

from ..errors import ApiError, ErrorCode
from ..models import PlayerProfile


def credit_points(user_sub: str, points: int) -> None:
    PlayerProfile.objects.get_or_create(user_sub=user_sub)
    if points:
        PlayerProfile.objects.filter(user_sub=user_sub).update(points=F("points") + points)


def _profile_data(profile: PlayerProfile) -> dict[str, Any]:
    return {
        "nick": profile.nick,
        "language": profile.language,
        "points": profile.points,
        "level": profile.level,
    }


class DatabaseProfileService:
    def get(self, actor: str) -> dict[str, Any]:
        profile, _ = PlayerProfile.objects.get_or_create(user_sub=actor)
        return _profile_data(profile)

    def update(self, actor: str, changes: dict[str, Any]) -> dict[str, Any]:
        if not changes or not changes.keys() <= {"nick", "language"}:
            raise ApiError(ErrorCode.BAD_REQUEST, "Only nick and language can be updated.")

        # Django bloquea la fila en PostgreSQL y actualiza solo los campos enviados.
        profile, _ = PlayerProfile.objects.update_or_create(user_sub=actor, defaults=changes)
        return _profile_data(profile)
