"""Exercise the owner's live queue with Granian, PostgreSQL and a real Chrome browser."""

import asyncio
import secrets
import socket

from django.conf import settings
from django.db import connection
from django.test import TransactionTestCase
from django.utils.translation import gettext, override
from granian.constants import Interfaces
from granian.server.embed import Server
from playwright.async_api import async_playwright, expect
from tenant_users.tenants.tasks import provision_tenant
from tenant_users.tenants.utils import create_public_tenant

from accounts.models import User
from AIMER2027.asgi import application
from website.jobs import claim
from website.models import ImagingJob


class WorkshopBrowserTests(TransactionTestCase):
    def setUp(self):
        self.assertEqual(connection.pg_version // 10000, 19)
        create_public_tenant("localhost", "central@example.test")
        self.password = secrets.token_urlsafe(24)
        self.jobs = {}
        for count, site in enumerate(("alpha", "beta", "gamma"), 1):
            owner = User.objects.create_user(f"{site}@example.test", self.password)
            tenant, _ = provision_tenant(site.title(), site, owner, schema_name=site)
            claim(
                tenant,
                {
                    "node": site,
                    "devices": [
                        {"id": "cpu", "name": "CPU"},
                        {"id": "detected-gpu:0", "name": f"{site} GPU"},
                        {"id": "detected-npu:0", "name": f"{site} NPU"},
                    ],
                },
            )
            self.jobs[site] = [
                job.pk
                for job in ImagingJob.objects.bulk_create(
                    [
                        ImagingJob(hospital=tenant, state="queued", task="segment")
                        for _ in range(count)
                    ]
                )
            ]

    async def test_owners_see_their_jobs_disappear_on_the_next_poll(self):
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            port = sock.getsockname()[1]
        server = Server(
            application,
            port=port,
            interface=Interfaces.ASGINL,
            static_path_route=["/static"],
            static_path_mount=[settings.BASE_DIR / "website" / "static"],
        )
        async with asyncio.TaskGroup() as tasks:
            tasks.create_task(server.serve())
            try:
                async with async_playwright() as playwright:
                    async with await playwright.chromium.launch(channel="chrome") as browser:
                        for site, language in (("alpha", "fr"), ("beta", "en"), ("gamma", "nl")):
                            with self.subTest(site=site, language=language):
                                async with await browser.new_context(locale=language) as context:
                                    await self.check_queue(
                                        await context.new_page(), site, port, language
                                    )
            finally:
                server.stop()

    async def check_queue(self, page, site, port, language):
        url = f"http://{site}.localhost:{port}/workshop/"
        await page.goto(url)
        await page.locator("#id_username").fill(f"{site}@example.test")
        await page.locator("#id_password").fill(self.password)
        await page.locator("form.stack button[type=submit]").click()
        await page.wait_for_url(url)
        await expect(page.locator("html")).to_have_attribute("lang", language)
        await expect(page.locator(".page-heading .overline")).to_have_text(site.title())
        await expect(page.locator("#compute-devices li")).to_contain_text(
            [f"{site} · CPU", f"{site} GPU", f"{site} NPU"]
        )

        ids = self.jobs[site]
        await expect(page.locator("#job-list li strong")).to_have_count(len(ids))
        payload = await page.evaluate(
            "async () => (await fetch(document.querySelector('#job-list').dataset.url)).json()"
        )
        self.assertCountEqual([job["id"] for job in payload["jobs"]], [str(pk) for pk in ids])
        self.assertEqual(payload["capacity"]["queued"], len(ids))
        await expect(page.locator("#compute-summary")).to_have_text(payload["capacity"]["summary"])

        with override(language):
            empty = gettext("Aucun traitement lancé.")
            summary = gettext("%(queued)s queued · %(running)s running") % {
                "queued": 0,
                "running": 0,
            }
        navigations = []
        page.on("framenavigated", lambda frame: navigations.append(frame.url))
        await ImagingJob.objects.filter(pk__in=ids).adelete()
        await expect(page.locator("#compute-summary")).to_have_text(summary, timeout=15000)
        await expect(page.locator("#job-list li")).to_have_text([empty])
        await expect(page.locator("#jobs-error")).to_be_hidden()
        self.assertEqual(navigations, [])
