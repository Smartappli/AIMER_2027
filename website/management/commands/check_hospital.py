import io
from uuid import uuid4

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

from website import envelope
from website.models import Client
from website.storage import client


class Command(BaseCommand):
    help = "Check hospital routing and storage, optionally exercising the enrolled medical keys."

    def add_arguments(self, parser):
        parser.add_argument("slug")
        parser.add_argument("--medical", action="store_true")

    def handle(self, *args, **options):
        slug = options["slug"]
        site = Client.objects.filter(
            schema_name=slug.replace("-", "_"),
            parent_hospital=None,
            domains__domain=f"{slug}.{settings.TENANT_USERS_DOMAIN}",
            domains__is_primary=True,
        ).first()
        if site is None:
            raise CommandError("The hospital domain is not provisioned")
        raw = client().raw
        raw.head_bucket(Bucket=settings.OBJECT_BUCKET)
        if raw.get_bucket_versioning(Bucket=settings.OBJECT_BUCKET).get("Status") != "Enabled":
            raise CommandError("The medical bucket requires versioning")
        self.stdout.write(f"Verified hospital {slug} (ID {site.pk}) and versioned private storage")
        if options["medical"]:
            key = f"hospitals/{site.pk}/{uuid4()}/probe.bin"
            sample = b"AIMER installation check"
            sealed, recovered = io.BytesIO(), io.BytesIO()
            envelope.seal(key, io.BytesIO(sample), sealed)
            sealed.seek(0)
            envelope.unseal(key, sealed, recovered)
            if recovered.getvalue() != sample:
                raise CommandError("Medical key round trip failed")
            self.stdout.write(
                "Verified institutional signing, encryption and recovery on synthetic data"
            )
