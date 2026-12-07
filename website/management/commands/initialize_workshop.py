import os
from getpass import getpass

from botocore.exceptions import ClientError
from django.conf import settings
from django.core.management.base import BaseCommand
from tenant_users.tenants.utils import create_public_tenant

from website.models import Client
from website.storage import client


class Command(BaseCommand):
    help = "Initialiser le stockage privé et le domaine de l’administration."

    def add_arguments(self, parser):
        parser.add_argument("--email", required=True)

    def handle(self, *args, **options):
        s3 = client()
        try:
            s3.head_bucket(Bucket=settings.OBJECT_BUCKET)
        except ClientError as exc:
            if exc.response["ResponseMetadata"]["HTTPStatusCode"] != 404:
                raise
            s3.create_bucket(Bucket=settings.OBJECT_BUCKET)
        if not Client.objects.filter(schema_name="public").exists():
            password = os.environ.get("AIMER_ADMIN_PASSWORD") or getpass(
                "Mot de passe administrateur : "
            )
            create_public_tenant(
                settings.TENANT_USERS_DOMAIN,
                options["email"],
                is_staff=True,
                is_superuser=True,
                owner_extra_data={"password": password},
            )
