"""Translate catalogue data using its literal source text, including percent signs."""

from django import template
from django.utils.translation import gettext

register = template.Library()
register.filter("evidence_text", gettext)
