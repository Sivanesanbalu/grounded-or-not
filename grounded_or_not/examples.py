"""Built-in demonstration examples for Grounded or Not."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class GroundingExample:
    """A self-contained reference + answer example."""

    name: str
    description: str
    reference: str
    answer: str


EXAMPLES: dict[str, GroundingExample] = {
    "supported": GroundingExample(
        name="supported",
        description="Every claim in the AI answer is directly supported by the reference.",
        reference=(
            "Solaris Cloud launched in 2022 as a managed PostgreSQL hosting platform. "
            "It provides automated daily backups and 99.95% uptime SLA for production clusters. "
            "Customers can deploy databases across three regions: US-East, EU-West, and Asia-Pacific."
        ),
        answer=(
            "Solaris Cloud launched in 2022 as a managed PostgreSQL hosting platform. "
            "It provides automated daily backups and a 99.95% uptime SLA for production clusters. "
            "Databases can be deployed across US-East, EU-West, and Asia-Pacific."
        ),
    ),
    "unsupported": GroundingExample(
        name="unsupported",
        description="Claims contradict the reference via numeric, negation, or fabricated details.",
        reference=(
            "Solaris Cloud launched in 2022 as a managed PostgreSQL hosting platform. "
            "It provides automated daily backups and 99.95% uptime SLA for production clusters. "
            "Solaris Cloud does not support Oracle or Microsoft SQL Server."
        ),
        answer=(
            "Solaris Cloud launched in 2019 as a managed PostgreSQL hosting platform. "
            "Solaris Cloud supports Oracle and Microsoft SQL Server. "
            "It also includes built-in blockchain ledger replication for enterprise clients."
        ),
    ),
    "partially_supported": GroundingExample(
        name="partially_supported",
        description="Mix of supported, uncertain, and unsupported claims.",
        reference=(
            "Aurora Electric released the Model R2 commuter bike in 2024. "
            "The bike weighs 16.5 kg and uses a removable 48V lithium-ion battery. "
            "Standard charging from empty to full takes 4 hours."
        ),
        answer=(
            "Aurora Electric released the Model R2 commuter bike in 2024. "
            "The bike weighs 16.5 kg and features a carbon-fiber frame with hydraulic disc brakes. "
            "Standard charging from empty to full takes 2 hours."
        ),
    ),
}
