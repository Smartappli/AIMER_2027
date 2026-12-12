"""Translate catalogue data using its literal source text, including percent signs."""

from decimal import Decimal

from django import template
from django.utils.formats import number_format
from django.utils.translation import gettext

from website.public_citations import citation_download
from website.study_exports import reviewed_digest

register = template.Library()
register.filter("evidence_text", gettext)
register.filter("reviewed_digest", reviewed_digest)
register.filter("citation_download", citation_download)


@register.filter
def evidence_number(value: str) -> str:
    """Localize the decimal separator and retain the precision printed by the study."""
    return number_format(Decimal(value))
