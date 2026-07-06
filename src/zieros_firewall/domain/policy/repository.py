from __future__ import annotations

from abc import abstractmethod

from zieros_firewall.domain.policy.entities import Policy
from zieros_firewall.domain.shared.repository import Repository


class PolicyRepository(Repository[Policy]):
    @abstractmethod
    async def get_active_policies(self) -> list[Policy]: ...
