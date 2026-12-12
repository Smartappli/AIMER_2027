"""Translate catalogue data using its literal source text, including percent signs."""

from decimal import Decimal

from django import template
from django.utils.formats import number_format
from django.utils.html import escape, format_html
from django.utils.translation import get_language, gettext

from website.public_citations import citation_download
from website.study_exports import reviewed_digest

register = template.Library()
register.filter("reviewed_digest", reviewed_digest)
register.filter("citation_download", citation_download)


@register.filter
def evidence_text(source: str) -> str:
    """Render a canonical English study string in the active language, marking fallbacks."""
    if not source or not source.strip():
        return ""
    translated = gettext(source)
    text = escape(translated)
    if translated == source and (get_language() or "en").split("-")[0] != "en":
        return format_html('<span lang="en">{}</span>', text)
    return text


@register.filter
def evidence_number(value: str) -> str:
    """Localize the decimal separator and retain the precision printed by the study."""
    return number_format(Decimal(value))
