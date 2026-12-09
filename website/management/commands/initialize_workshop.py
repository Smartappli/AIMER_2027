import os
import re
from getpass import getpass
from pathlib import Path

from botocore.exceptions import ClientError
from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.core.validators import validate_email
from django.db import transaction
from django_tenants.utils import schema_exists
from tenant_users.tenants.tasks import provision_tenant
from tenant_users.tenants.utils import create_public_tenant

from accounts.models import User
from website.models import Client, Domain
from website.storage import client


class Command(BaseCommand):
    help = "Initialiser le stockage privé et le domaine de l’administration."

    def add_arguments(self, parser):
        parser.add_argument("--email", required=True)
        parser.add_argument("--admin-password-file", type=Path)
        parser.add_argument("--hospital", help="Hospital subdomain label")
        parser.add_argument("--hospital-name")
        parser.add_argument("--owner-email")
        parser.add_argument("--owner-password-file", type=Path)

    def handle(self, *args, **options):
        slug = options["hospital"]
        if slug:
            if (
                not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", slug)
                or len(slug) > 50
                or slug in {"public", "www"}
                or not options["hospital_name"]
                or len(options["hospital_name"]) > 100
                or not options["owner_email"]
                or options["owner_email"].casefold() == options["email"].casefold()
            ):
                raise CommandError("Supply a hospital label, name and a separate owner email")
            validate_email(options["email"])
            validate_email(options["owner_email"])
        s3 = client()
        try:
            s3.head_bucket(Bucket=settings.OBJECT_BUCKET)
        except ClientError as exc:
            if exc.response["ResponseMetadata"]["HTTPStatusCode"] != 404:
                raise
            s3.create_bucket(Bucket=settings.OBJECT_BUCKET)
        if (
            slug
            and s3.raw.get_bucket_versioning(Bucket=settings.OBJECT_BUCKET).get("Status")
            != "Enabled"
        ):
            s3.raw.put_bucket_versioning(
                Bucket=settings.OBJECT_BUCKET, VersioningConfiguration={"Status": "Enabled"}
            )
        self.provision(options)

    @transaction.atomic
    def provision(self, options):
        public = Client.objects.select_for_update().filter(schema_name="public").first()
        if public is None:
            password = (
                options["admin_password_file"].read_text().strip()
                if options["admin_password_file"]
                else os.environ.get("AIMER_ADMIN_PASSWORD")
                or getpass("Mot de passe administrateur : ")
            )
            if not password:
                raise CommandError("The administrator password is empty")
            public, _, _ = create_public_tenant(
                settings.TENANT_USERS_DOMAIN,
                options["email"],
                is_staff=True,
                is_superuser=True,
                owner_extra_data={"password": password},
            )
        if not (slug := options["hospital"]):
            return
        if (
            public.owner.email.casefold() != options["email"].casefold()
            or not public.domains.filter(
                domain=settings.TENANT_USERS_DOMAIN, is_primary=True
            ).exists()
        ):
            raise CommandError(
                "The existing public domain or administrator differs from this installation"
            )
        schema = slug.replace("-", "_")
        host = f"{slug}.{settings.TENANT_USERS_DOMAIN}"
        email = options["owner_email"]
        site = Client.objects.filter(schema_name=schema).first()
        if site is not None:
            if (
                site.parent_hospital_id
                or site.slug != slug
                or site.owner.email.casefold() != email.casefold()
                or not site.domains.filter(domain=host, is_primary=True).exists()
            ):
                raise CommandError("The existing hospital identity differs from this installation")
        else:
            if schema_exists(schema) or Domain.objects.filter(domain__iexact=host).exists():
                raise CommandError("The hospital schema or domain is already in use")
            owner = User.objects.filter(email__iexact=email).first()
            if owner is None:
                password_file = options["owner_password_file"]
                password = (
                    password_file.read_text().strip()
                    if password_file
                    else getpass("Hospital owner password: ")
                )
                if not password:
                    raise CommandError("The owner password is empty")
                owner = User.objects.create_user(email, password)
            if not owner.is_active:
                raise CommandError("The specified owner is inactive")
            site, _ = provision_tenant(options["hospital_name"], slug, owner, schema_name=schema)
        self.stdout.write(
            f"Hospital {host} is configured. Medical key registry tenant ID: {site.pk}"
        )
