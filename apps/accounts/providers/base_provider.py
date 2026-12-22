from abc import ABC, abstractmethod

from django.db.models import Q


class BaseAuthProvider(ABC):
    """Base authentication provider for panel-specific account tables."""

    model = None

    def _find_by_identifier(self, identifier: str):
        identifier = (identifier or "").strip()
        if not identifier:
            return None
        return self.model.objects.filter(
            Q(email__iexact=identifier) | Q(phone=identifier),
            is_delete=False,
        ).first()

    def authenticate(self, identifier: str, password: str):
        user = self._find_by_identifier(identifier)
        if user is None:
            return None
        if user.check_password(password):
            return user
        return None

    def get_user(self, user_id: int):
        return self.model.objects.filter(
            id=user_id,
            is_active=True,
            is_delete=False,
        ).first()

    @abstractmethod
    def get_panel(self) -> str:
        pass
