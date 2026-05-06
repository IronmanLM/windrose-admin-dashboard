from __future__ import annotations

from app.models import CharacterPatch, CharacterProfile, Member
from app.services.character_store import CharacterStore


class MemberService:
    def __init__(self, store: CharacterStore) -> None:
        self.store = store

    def list_members(self) -> list[Member]:
        members = self.store.list_members()
        return sorted(members, key=lambda item: (not item.online, item.display_name.lower()))

    def get_character(self, player_id: str) -> CharacterProfile:
        return self.store.get_character(player_id)

    def update_character(self, player_id: str, patch: CharacterPatch) -> CharacterProfile:
        return self.store.update_character(player_id, patch)
