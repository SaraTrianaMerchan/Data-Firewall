from __future__ import annotations

from zieros_firewall.domain.ingestion.entities import InformationAsset
from zieros_firewall.domain.shared.repository import Repository


class AssetRepository(Repository[InformationAsset]):
    pass
