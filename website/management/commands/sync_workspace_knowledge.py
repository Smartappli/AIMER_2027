from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db.models import Q

from website.models import KnowledgeDocument
from website.workspace_search import SourceUnavailable, sync_document


class Command(BaseCommand):
    help = "Retry pending private knowledge index updates and withdrawals."

    def add_arguments(self, parser):
        parser.add_argument(
            "--rebuild", action="store_true", help="Reindex all active private sources"
        )

    def handle(self, *args, **options):
        if options["rebuild"]:
            KnowledgeDocument.objects.filter(withdrawn=False, superseded=False).update(
                indexed=False, embedding_indexed=False
            )
        failed = 0
        pending = Q(indexed=False) | Q(withdrawn=True)
        if settings.WORKSPACE_EMBEDDING_URL:
            pending |= Q(embedding_indexed=False, superseded=False)
        for pk in KnowledgeDocument.objects.filter(pending).values_list("pk", flat=True).iterator():
            try:
                if not sync_document(pk):
                    failed += 1
            except SourceUnavailable:
                failed += 1
        if failed:
            raise CommandError(f"{failed} private source updates remain pending.")
