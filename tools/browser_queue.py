"""Exercise the owner's live queue with Granian, PostgreSQL and a real Chrome browser."""

import asyncio
import base64
import csv
import json
import math
import os
import re
import secrets
import socket
from datetime import timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from uuid import uuid4

import httpx
from asgiref.sync import sync_to_async
from django.conf import settings
from django.contrib import admin
from django.db import connection
from django.template.loader import render_to_string
from django.test import TransactionTestCase, override_settings
from django.utils import timezone
from django.utils.translation import gettext, override
from granian.constants import Interfaces
from granian.server.embed import Server
from playwright.async_api import async_playwright, expect
from tenant_users.tenants.tasks import provision_tenant
from tenant_users.tenants.utils import create_public_tenant

from accounts.models import User
from AIMER2027.asgi import application
from imaging.workshop_ml.study_cards import approved_cards
from tools.fixtures.medical_kms import FixtureKMS, provision
from website import record_keys, reviews, workspace_search
from website.evaluations import record_vote
from website.jobs import claim
from website.models import (
    Client,
    HospitalBallot,
    ImagingJob,
    KnowledgeBase,
    ModelStudy,
    RecommendationPanel,
    StudySite,
)


class WorkshopBrowserTests(TransactionTestCase):
    def setUp(self):
        self.assertEqual(connection.pg_version // 10000, 19)
        create_public_tenant("localhost", "central@example.test")
        self.password = secrets.token_urlsafe(24)
        self.jobs = {}
        arms = ["hybrid", "multiagent"]
        panel = RecommendationPanel.objects.create(
            question="Segmentation",
            goal="segmentation",
            edition="browser-test",
            snapshots={
                arm: [{"model": "Test", "library": "Test", "references": []}] for arm in arms
            },
        )
        for count, site in enumerate(("alpha", "beta", "gamma"), 1):
            owner = User.objects.create_user(f"{site}@example.test", self.password)
            tenant, _ = provision_tenant(site.title(), site, owner, schema_name=site)
            ballot = HospitalBallot.objects.create(
                panel=panel, hospital=tenant, arm_order=arms[::-1] if site == "beta" else arms
            )
            if site == "alpha":
                self.ballot = ballot
            else:
                ratings = {"a_relevance": 4, "a_evidence": 5, "b_relevance": 1, "b_evidence": 2}
                self.assertTrue(record_vote(ballot, owner, ratings))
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
            static_path_route=["/static/admin", "/static/website/avatars", "/static"],
            static_path_mount=[
                Path(admin.__file__).parent / "static" / "admin",
                settings.BASE_DIR / "docs" / "avatars" / "assets",
                settings.BASE_DIR / "website" / "static",
            ],
        )
        async with asyncio.TaskGroup() as tasks:
            tasks.create_task(server.serve())
            try:
                async with async_playwright() as playwright:
                    async with await playwright.chromium.launch(
                        channel=os.getenv("WORKSHOP_BROWSER_CHANNEL", "chrome") or None,
                        args=["--use-angle=swiftshader", "--enable-unsafe-swiftshader"],
                    ) as browser:
                        async with await browser.new_page() as admin_login:
                            await admin_login.goto(f"http://localhost:{port}/admin/login/")
                            await expect(admin_login.locator("#login-form")).to_be_visible()
                            await expect(admin_login.locator("html")).to_have_attribute(
                                "data-theme", "auto"
                            )
                        for site, language in (("alpha", "fr"), ("beta", "en"), ("gamma", "nl")):
                            with self.subTest(site=site, language=language):
                                async with await browser.new_context(locale=language) as context:
                                    page = await context.new_page()
                                    await self.check_queue(page, site, port, language)
                                    if site == "alpha":
                                        await self.check_narrow_portal(context, port)
                                        await self.check_task_forms(browser, context, port)
                                        await self.check_study_progress(page, port)
                                        await self.check_annotation(page, port)
                                        await self.check_mask_comparison(page, port)
                                        await self.check_presenters(page, port)
                                        await self.check_generation_retry(page, port)
                                        await self.check_stalled_refresh(browser, context, port)
                                        await self.check_refresh_recovery(context, port)
            finally:
                server.stop()

    async def check_narrow_portal(self, context, port):
        async with await context.new_page() as page:
            await page.set_viewport_size({"width": 320, "height": 800})
            await page.goto(f"http://alpha.localhost:{port}/modeles/")
            for name, help_id in (
                ("q", "local-question-help"),
                ("public_query", "public-keywords-help"),
            ):
                help_text = await page.locator(f"#{help_id}").inner_text()
                self.assertTrue(help_text.strip())
                await expect(page.locator(f'input[name="{name}"]')).to_have_accessible_description(
                    help_text
                )
            await page.goto(f"http://alpha.localhost:{port}/workshop/validation/")
            region = page.get_by_role("region", name="Historique de validation")
            await page.locator("main details summary").focus()
            await page.keyboard.press("Tab")
            await expect(region).to_be_focused()
            await page.keyboard.press("ArrowRight")
            await expect(region).not_to_have_js_property("scrollLeft", 0)
            self.assertTrue(
                await page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            )
            await page.keyboard.press("Tab")
            await expect(region).not_to_be_focused()
            await page.goto(f"http://alpha.localhost:{port}/workshop/demo/")
            await page.locator("select[name=threshold]").select_option("50")
            await page.get_by_role("button", name="Actualiser les détections").click()
            await page.get_by_text("Comparer la précision et le rappel").focus()
            await page.keyboard.press("Enter")
            rates = page.locator(".practice dd")
            await expect(rates.first).to_be_visible()
            await expect(rates).to_have_text(["3/4 (75 %)", "3/4 (75 %)"])
            await expect(page.get_by_text("Les totaux coïncident.")).to_be_visible()
            grid = page.locator(".practice .phantom")
            self.assertTrue(
                await grid.evaluate("""table => {
                    const panel = table.parentElement;
                    const style = getComputedStyle(panel);
                    const available = panel.clientWidth - parseFloat(style.paddingLeft)
                        - parseFloat(style.paddingRight);
                    return table.offsetWidth <= Math.ceil(available)
                        && [...table.querySelectorAll("td")].every(td => td.scrollWidth <= td.clientWidth);
                }""")
            )
            self.assertTrue(
                await page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            )

    async def check_refresh_recovery(self, context, port):
        tenant = await Client.objects.aget(schema_name="alpha")
        seed = await ImagingJob.objects.acreate(hospital=tenant, task="segment", state="done")
        study = await ModelStudy.objects.acreate(title="Suivi", seed=seed, mode="individual")
        await StudySite.objects.acreate(study=study, tenant=tenant, position=1)
        workshop = f"http://alpha.localhost:{port}/workshop/"
        study_url = f"{workshop}etudes/{study.pk}/"
        interrupted = "Actualisation interrompue. Les dernières données reçues restent affichées."
        restored = "Actualisation rétablie. Les données affichées sont à jour."
        for url, poll, control_selector in (
            (workshop, f"{workshop}progress/?capacity=1", f"#result-{seed.pk}"),
            (study_url, study_url, "#study-training [name=dataset]"),
        ):
            async with await context.new_page() as page:
                ready = asyncio.Event()
                failures = 0

                async def interrupt_twice(route):
                    nonlocal failures
                    if route.request.resource_type == "fetch" and failures < 2:
                        await ready.wait()
                        failures += 1
                        await route.fulfill(status=503, body="")
                    else:
                        await route.continue_()

                await page.route(poll, interrupt_twice)
                await page.goto(url)
                status = page.locator("#refresh-status")
                await expect(status).to_have_role("status")
                await expect(status).to_have_attribute("aria-atomic", "true")
                await expect(status).to_be_empty()
                await status.evaluate("""el => {
                    window.refreshMessages = [];
                    new MutationObserver(() => window.refreshMessages.push(el.textContent))
                        .observe(el, {childList: true, subtree: true, characterData: true});
                }""")
                control = page.locator(control_selector)
                if url == study_url:
                    await control.fill("donnees-en-cours")
                await control.focus()
                ready.set()
                await expect(status).to_have_text(interrupted, timeout=15000)
                await expect(control).to_be_focused()
                await expect(status).to_have_text(restored, timeout=25000)
                await expect(control).to_be_focused()
                if url == study_url:
                    await expect(control).to_have_value("donnees-en-cours")
                self.assertEqual(failures, 2)
                self.assertEqual(
                    await page.evaluate("window.refreshMessages"), [interrupted, restored]
                )
        await self.check_refresh_pause(context, workshop, study_url)

    async def check_refresh_pause(self, context, workshop, study_url):
        state = await context.storage_state()
        async with await context.browser.new_context(
            storage_state=state, locale="fr", java_script_enabled=False
        ) as without_scripts:
            page = await without_scripts.new_page()
            for url in (workshop, study_url):
                await page.goto(url)
                await expect(page.locator("#refresh-toggle")).to_be_hidden()
        async with await context.browser.new_context(storage_state=state, locale="fr") as isolated:
            page = await isolated.new_page()
            await page.clock.install(time="2026-01-01T10:00:00Z")
            await page.clock.pause_at("2026-01-01T10:00:10Z")
            body_ready = asyncio.Event()
            await page.expose_function("bodyReady", body_ready.set)
            for url, endpoint, selector, method in (
                (workshop, f"{workshop}progress/?capacity=1", "#compute-summary", "json"),
                (study_url, study_url, "#study-progress", "text"),
            ):
                await page.goto(url)
                snapshots = iter(("Première lecture", "Données courantes"))

                async def snapshot(route):
                    label = next(snapshots, "Lecture supplémentaire")
                    if method == "json":
                        await route.fulfill(
                            json={"jobs": [], "capacity": {"summary": label, "devices": []}}
                        )
                    else:
                        await route.fulfill(
                            content_type="text/html", body=f'<div id="study-progress">{label}</div>'
                        )

                await page.route(endpoint, snapshot)
                # Hold the first body after the transport has succeeded, so even aborting
                # the fetch cannot make this late result disappear from the test.
                body_ready.clear()
                await page.evaluate(
                    """method => {
                    const fetch = window.fetch;
                    window.refreshCount = 0;
                    window.fetch = async (...args) => {
                        const first = ++window.refreshCount === 1;
                        const response = await fetch(...args);
                        if (first) {
                            const read = response[method].bind(response);
                            response[method] = async () => {
                                const value = await read();
                                await new Promise(resolve => {
                                    window.releaseBody = resolve;
                                    window.bodyReady();
                                });
                                return value;
                            };
                        }
                        return response;
                    };
                }""",
                    method,
                )
                data = page.locator(selector)
                initial = await data.inner_text()
                toggle = page.locator("#refresh-toggle")
                await expect(toggle).to_have_accessible_name("Mettre l’actualisation en pause")
                await page.clock.fast_forward(6000)
                await asyncio.wait_for(body_ready.wait(), timeout=8)
                await toggle.press("Enter")
                await expect(toggle).to_have_accessible_name("Reprendre l’actualisation")
                await page.evaluate("window.releaseBody()")
                await page.clock.fast_forward(60000)
                self.assertEqual(await data.inner_text(), initial)
                self.assertEqual(await page.evaluate("window.refreshCount"), 1)
                await toggle.press("Enter")
                await page.clock.run_for(1)
                await expect(data).to_have_text("Données courantes")
                await expect(toggle).to_have_accessible_name("Mettre l’actualisation en pause")
                self.assertEqual(await page.evaluate("window.refreshCount"), 2)
                await page.unroute(endpoint, snapshot)

    async def check_task_forms(self, browser, authenticated_context, port):
        async with await browser.new_context(
            storage_state=await authenticated_context.storage_state(),
            locale="fr",
            java_script_enabled=False,
        ) as context:
            page = await context.new_page()
            await self.check_keyboard_navigation(page, port)
            await self.check_language_after_member_error(page, port)
            await self.check_private_sources(page, port)
            await page.goto(f"http://alpha.localhost:{port}/workshop/")
            launch = page.locator("#launch")
            fields = {
                "segment": {
                    "images",
                    "masks",
                    "encoder",
                    "decoder",
                    "compute_preference",
                    "epochs",
                },
                "count": {"images"},
                "federated": {"compute_preference", "epochs"},
                "train_counter": {"dataset", "compute_preference", "epochs"},
            }
            if "alpha" in settings.ORTHANC_TENANTS:
                fields["count"].update({"orthanc_id", "orthanc_resource"})
            for task, expected in fields.items():
                if task != "segment":
                    link = launch.locator(f'a[href="?task={task}#launch"]')
                    await link.focus()
                    await link.press("Enter")
                await expect(launch.locator('input[name="task"]')).to_have_value(task)
                await expect(launch.locator('[aria-current="page"]')).to_be_visible()
                controls = launch.locator('input:not([type="hidden"]), select')
                self.assertEqual(
                    {await field.get_attribute("name") for field in await controls.all()}, expected
                )
            await launch.locator('[name="dataset"]').fill("synthetic-demo")
            await launch.locator('[name="epochs"]').fill("3")
            await launch.locator('button[type="submit"]').click()
            await expect(launch.locator('input[name="task"]')).to_have_value("segment")
            job = await ImagingJob.objects.aget(hospital__schema_name="alpha", task="train_counter")
            self.assertEqual((job.dataset, job.epochs), ("synthetic-demo", 3))
            await page.get_by_role("link", name="Historique des traitements").click()
            await page.get_by_label("Identifiant du traitement (UUID)").fill(str(job.pk))
            await page.get_by_label("État du traitement").select_option("queued")
            await page.get_by_role("button", name="Filtrer les traitements").click()
            await expect(page.get_by_role("rowheader", name=str(job.pk))).to_be_visible()
            await expect(page.get_by_role("cell", name="En attente", exact=True)).to_be_visible()
            await page.set_viewport_size({"width": 320, "height": 720})
            region = page.get_by_role("region", name="Résultats du traitement")
            await page.get_by_role("button", name="Filtrer les traitements").focus()
            await page.keyboard.press("Tab")
            await expect(region).to_be_focused()
            self.assertLessEqual(await page.locator("html").evaluate("el => el.scrollWidth"), 320)
            await region.press("ArrowRight")
            await expect(region).not_to_have_js_property("scrollLeft", 0)
            await page.get_by_label("État du traitement").select_option("done")
            await page.get_by_role("button", name="Filtrer les traitements").click()
            await expect(
                page.get_by_text("Aucun traitement ne correspond à la recherche.")
            ).to_be_visible()
            await self.check_citation_download(page, port)
            await self.check_input_profile_example(page, port)
            await self.check_evaluation_download(page, port)
            await self.check_quarantine_acknowledgement(page, port, job.hospital_id)

    async def check_language_after_member_error(self, page, port):
        dashboard = f"http://alpha.localhost:{port}/"
        await page.goto(dashboard)
        await expect(page).to_have_title("Tableau de bord · Alpha · AIMER2027")
        await page.locator('#main-content input[name="email"]').fill("alpha@example.test")
        await page.get_by_role("button", name="Ajouter à l’espace").press("Enter")
        await expect(page.get_by_text("Ce compte est déjà membre de cet espace.")).to_be_visible()
        language = page.locator("#site-language")
        apply_language = page.locator("form.language button")
        await language.select_option("en")
        await apply_language.press("Enter")
        await expect(page).to_have_url(dashboard + "#add-title")
        await expect(page).to_have_title("Dashboard · Alpha · AIMER2027")
        await expect(page.get_by_role("heading", name="Add a member")).to_be_focused()
        await page.keyboard.press("Tab")
        await expect(page.locator('#main-content input[name="email"]')).to_be_focused()
        await language.select_option("fr")
        await apply_language.press("Enter")
        await expect(page.locator("html")).to_have_attribute("lang", "fr")

    async def check_input_profile_example(self, page, port):
        await page.goto(f"http://alpha.localhost:{port}/modeles/")
        link = page.get_by_role("link", name="Télécharger un exemple fictif de profil (JSON)")
        async with page.expect_download() as downloading:
            await link.click()
        download = await downloading.value
        self.assertEqual(download.suggested_filename, "input-profile-example.json")
        with TemporaryDirectory() as directory:
            profile = Path(directory) / download.suggested_filename
            await download.save_as(profile)
            with patch("website.catalogue_client.AsyncClient.post") as recommend:
                inspect = page.get_by_role("button", name="Vérifier le profil sans rechercher")
                await inspect.click()
                file_input = page.locator("#input-profile")
                await expect(file_input).to_be_focused()
                await expect(file_input).to_have_accessible_description(
                    re.compile("Choisissez un profil JSON agrégé à vérifier")
                )
                await file_input.set_input_files(profile)
                await inspect.click()
                await expect(
                    page.get_by_role("heading", name="Profil des données d’entrée")
                ).to_be_visible()
                await expect(
                    page.get_by_text(
                        "Couverture des annotations pour la tâche choisie · Masques de pixels · 1 / 2"
                    )
                ).to_be_visible()
                await expect(
                    page.get_by_text("Identifiez le sous-ensemble annoté", exact=False)
                ).to_be_visible()
                await expect(
                    page.get_by_text("Entraînement / Validation · Indisponible")
                ).to_be_visible()
                recommend.assert_not_awaited()

    async def check_quarantine_acknowledgement(self, page, port, hospital_id):
        lease = uuid4()
        job = await ImagingJob.objects.acreate(
            hospital_id=hospital_id,
            task="segment",
            state="review",
            review_lease=lease,
            review_expires=timezone.now() + timedelta(minutes=10),
        )
        report = {
            "decision": "quarantine",
            "policy": job.review_policy,
            "digest": "a" * 64,
            "sites": {
                site: {"metrics": {}, "reasons": ["insufficient_reference"]}
                for site in settings.MODEL_REVIEW_SITES
            },
        }
        self.assertEqual(await sync_to_async(reviews.decide)(job.pk, str(lease), report), 200)
        await job.arefresh_from_db()
        await page.goto(f"http://alpha.localhost:{port}/workshop/jobs/?job={job.pk}")
        row = page.get_by_role("row").filter(has=page.get_by_role("rowheader", name=str(job.pk)))
        await row.get_by_role("link", name="Lire le compte rendu de validation").click()
        await expect(page).to_have_url(
            f"http://alpha.localhost:{port}/workshop/validation/#review-{job.pk}"
        )
        card = page.locator(f"#review-{job.pk}")
        await expect(card.get_by_text("Enregistrement de la décision", exact=True)).to_be_visible()
        self.assertEqual(
            await card.locator("dl time").evaluate_all("nodes => nodes.map(n => n.dateTime)"),
            [job.created.isoformat(), job.review_recorded_at.isoformat()],
        )
        button = card.get_by_role("button", name="Prendre en charge la quarantaine")
        await button.click()
        await expect(card.get_by_text("Quarantaine prise en charge le")).to_be_visible()
        await expect(button).to_have_count(0)
        await job.arefresh_from_db()
        self.assertEqual(job.state, ImagingJob.State.QUARANTINE)
        self.assertIsNotNone(job.quarantine_acknowledged_at)

    async def check_evaluation_download(self, page, port):
        await page.goto(f"http://alpha.localhost:{port}/modeles/evaluations/{self.ballot.pk}/")
        export = page.get_by_role("link", name="Télécharger les moyennes (CSV)")
        await expect(export).to_have_count(0)
        for field, score in (
            ("a_relevance", 4),
            ("a_evidence", 5),
            ("b_relevance", 1),
            ("b_evidence", 2),
        ):
            await page.locator(f'input[name="{field}"]').fill(str(score))
        await page.get_by_role("button", name="Enregistrer les notes de l’hôpital").click()
        await expect(
            page.get_by_role("heading", name="Notes moyennes des trois hôpitaux")
        ).to_be_visible()
        async with page.expect_download() as downloading:
            await export.click()
        download = await downloading.value
        self.assertEqual(
            download.suggested_filename, f"aimer-evaluation-{self.ballot.panel_id}.csv"
        )
        with (await download.path()).open(encoding="utf-8", newline="") as stream:
            header, *rows = csv.reader(stream)
        self.assertEqual(
            header, ["panel_id", "method", "hospitals", "mean_relevance", "mean_evidence"]
        )
        self.assertEqual(
            rows,
            [
                [str(self.ballot.panel_id), "hybrid", "3", "3.00", "4.00"],
                [str(self.ballot.panel_id), "multiagent", "3", "2.00", "3.00"],
            ],
        )
        await page.goto(f"http://alpha.localhost:{port}/modeles/evaluations/")
        await page.get_by_label("Identifiant de l’évaluation (UUID)").fill(
            rows[0][header.index("panel_id")]
        )
        await page.get_by_role("button", name="Filtrer les évaluations").click()
        await page.get_by_role("link", name="Segmentation", exact=True).click()
        await expect(page).to_have_url(
            f"http://alpha.localhost:{port}/modeles/evaluations/{self.ballot.pk}/"
        )
        await expect(export).to_be_visible()

    async def check_citation_download(self, page, port):
        source = {
            "source": "pubmed",
            "status": "ok",
            "limit": 4,
            "attempts": [
                {
                    "strategy": "precise",
                    "query": '"polyp"[Title/Abstract]',
                    "status": "ok",
                    "count": 1,
                }
            ],
            "publications": [
                {
                    "id": "pmid:123",
                    "title": "Synthetic citation",
                    "url": "https://pubmed.ncbi.nlm.nih.gov/123/",
                }
            ],
        }
        response = httpx.Response(
            200,
            json={"literature": [source]},
            request=httpx.Request("POST", "http://knowledge/recommend"),
        )
        with patch("website.catalogue_client.AsyncClient.post", return_value=response) as recommend:
            await page.goto(f"http://alpha.localhost:{port}/modeles/?public_query=polyp")
            await page.get_by_text("Stratégie de recherche", exact=True).click()
            await expect(page.get_by_text('"polyp"[Title/Abstract]', exact=True)).to_be_visible()
            async with page.expect_download() as downloading:
                await page.get_by_role("link", name="Télécharger ces références (CSL-JSON)").click()
            file = await downloading.value
            self.assertEqual(file.suggested_filename, "aimer-pubmed.json")
            records = json.loads((await file.path()).read_bytes())
            self.assertEqual([record["id"] for record in records], ["pmid:123"])
            recommend.assert_awaited_once()

    async def check_study_progress(self, page, port):
        hospital = await Client.objects.aget(schema_name="alpha")
        seed = await ImagingJob.objects.acreate(hospital=hospital, task="segment", state="done")
        study = await ModelStudy.objects.acreate(seed=seed, mode="average", title="Study progress")
        await study.training_jobs.acreate(
            hospital=hospital, task="segment", aggregate=True, state="failed"
        )
        await page.goto(f"http://alpha.localhost:{port}/workshop/etudes/{study.pk}/")
        progress = page.locator("#study-progress")
        original = await progress.evaluate_handle("node => node")
        csrf = progress.locator('input[name="csrfmiddlewaretoken"]')
        initial_token = await csrf.input_value()
        retry = progress.locator('button[value="retry-aggregate"]')
        await retry.focus()

        await expect(csrf).not_to_have_value(initial_token, timeout=15000)
        self.assertTrue(await original.evaluate("node => node.isConnected"))
        await expect(retry).to_be_focused()

        response = await retry.evaluate("""async button => {
            const form = button.form;
            const response = await fetch(form.getAttribute('action'), {
                method: form.method, body: new FormData(form, button),
            });
            return {status: response.status, redirected: response.redirected, url: response.url};
        }""")
        self.assertEqual(response, {"status": 200, "redirected": True, "url": page.url})
        await expect(progress.get_by_role("cell", name="En attente", exact=True)).to_be_visible(
            timeout=15000
        )
        await expect(retry).to_have_count(0)
        await expect(progress).to_be_focused()

    async def check_generation_retry(self, page, port):
        response = await page.goto(f"http://alpha.localhost:{port}/modeles/")
        headers = {"Content-Security-Policy": response.headers["content-security-policy"]}
        url = f"http://alpha.localhost:{port}/generation-retry-fixture/"
        card = next(iter(approved_cards().values()))
        references = [
            {"title": "First article", "url": "/article/1/"},
            {"title": "Second article", "url": "/article/2/"},
        ]
        answer = {
            "generation_status": "warming",
            "catalog_status": "ok",
            "advice": {
                "candidates": [{"study": card, "model": card["model"], "library": card["library"]}]
            },
            "matches": [{"model": card["model"], "references": references}],
        }
        with override("fr"):
            template = "website/evidence_public.html"
            initial = render_to_string(
                template, {"generation_ticket": "test", "csrf_token": "test", "answer": answer}
            )
            terminal = {**answer, "generation_status": "no_selection"}
            unchanged = render_to_string(template, {"answer": terminal})

            def result_with_references(items):
                matches = [{"model": card["model"], "references": items}]
                return render_to_string(template, {"answer": {**terminal, "matches": matches}})

            link_changed = result_with_references(
                [{**references[0], "url": "/revised/"}, references[1]]
            )
            reordered = result_with_references(list(reversed(references)))
            updated = render_to_string(
                template,
                {
                    "submitted": {"q": "What is Dice?"},
                    "answer": {
                        "route": "cag",
                        "generation_status": "applied",
                        "guide": {
                            "title": "Methods guide",
                            "passages": [{"text": "Dice measures overlap."}],
                        },
                    },
                },
            )
            ready = gettext("Updated results are available.")
            current = gettext("The displayed results are up to date.")
            pending = gettext(
                "The current results are available while the local synthesis is pending."
            )
            unavailable = gettext(
                "The private generator is unavailable. Catalogue rankings are shown."
            )
            action = gettext("Show updated results")
            fallback = gettext("Run the search again later to check for updated results.")
            export_label = gettext("Download the reviewed study card (JSON, English)")
        initial = '<details id="private" open><summary>Private source</summary></details>' + initial

        async def open_results(route):
            await route.fulfill(
                content_type="text/html; charset=utf-8", headers=headers, body=initial
            )

        async with await page.context.browser.new_page(java_script_enabled=False) as no_js:
            await no_js.route(url, open_results)
            await no_js.goto(url)
            await expect(no_js.get_by_role("status")).to_have_text(pending)
            await expect(no_js.get_by_text(fallback)).to_be_visible()
            await expect(no_js.get_by_role("button", name=action)).to_have_count(0)
        await page.route(url, open_results)

        async def respond(route):
            status = next(statuses)
            if status == 0:
                await route.abort()
            else:
                await route.fulfill(
                    status=status,
                    content_type="text/html; charset=utf-8",
                    body=reply if status == 200 else "",
                )

        await page.route("**/modeles/synthese/", respond)
        for expected, reply, codes, delays in (
            (ready, updated, [0, 503, 202, 200], [3000, 3000, 6000, 3000]),
            (current, unchanged, [200], [3000]),
            (ready, link_changed, [200], [3000]),
            (ready, reordered, [200], [3000]),
            (unavailable, "", [403], [3000]),
            (unavailable, "<main>Unexpected response</main>", [200], [3000]),
        ):
            statuses = iter(codes)
            await page.goto(url)
            status = page.locator("#generation-retry").get_by_role("status")
            button = page.get_by_role("button", name=action)
            await expect(status).to_have_text(pending)
            await expect(button).to_be_hidden()
            disclosure = page.locator("#public-evidence summary")
            await disclosure.focus()
            await page.keyboard.press("Enter")
            export = page.get_by_role("link", name=export_label)
            await export.focus()
            await expect(export).to_be_focused()
            await page.evaluate("""() => {
                const original = window.setTimeout.bind(window);
                window.retryDelays = [];
                window.setTimeout = (fn, delay, ...args) => {
                    if (fn.name !== "resumeGeneration") return original(fn, delay, ...args);
                    window.retryDelays.push(delay);
                    return original(fn, 0);
                };
            }""")
            await page.add_script_tag(url="/static/website/generation-retry.js")
            await expect(status).to_have_text(expected)
            self.assertEqual(await page.evaluate("window.retryDelays"), delays)
            await expect(export).to_be_focused()
            await expect(page.locator("#public-evidence details")).to_have_js_property("open", True)
            await expect(page.get_by_text("Dice measures overlap.")).to_have_count(0)
            first_article = page.get_by_role("link", name="First article")
            await expect(first_article).to_have_attribute("href", "/article/1/")
            if expected == ready:
                await expect(page.get_by_text(fallback)).to_be_hidden()
                await disclosure.focus()
                await page.keyboard.press("Shift+Tab")
                await expect(button).to_be_focused()
                await page.keyboard.press("Enter")
                await expect(page.locator("#public-evidence-heading")).to_be_focused()
                await expect(status).to_have_count(0)
                if reply == updated:
                    await expect(page.get_by_role("heading", name="What is Dice?")).to_be_focused()
                    await expect(page.get_by_text("Dice measures overlap.")).to_be_visible()
                elif reply == link_changed:
                    await expect(first_article).to_have_attribute("href", "/revised/")
                else:
                    await expect(page.locator("#public-evidence .roster a")).to_have_text(
                        ["Second article", "First article"]
                    )
            else:
                await expect(button).to_be_hidden()
                if expected == current:
                    await expect(page.locator("#public-evidence")).to_have_attribute(
                        "data-generation-status", "no_selection"
                    )
                    await expect(page.get_by_text(fallback)).to_be_hidden()
                else:
                    await expect(page.get_by_text(fallback)).to_be_visible()
            await expect(page.locator("#private")).to_have_js_property("open", True)

    async def check_mask_opacity(self, page):
        source = await page.evaluate("""() => {
            const image = document.createElement('canvas');
            image.width = image.height = 16;
            return image.toDataURL('image/png').split(',')[1];
        }""")
        await page.locator("#annotation-source").set_input_files(
            {"name": "clear.png", "mimeType": "image/png", "buffer": base64.b64decode(source)}
        )
        canvas = page.locator("#annotation canvas")
        await expect(canvas).to_be_visible()
        await canvas.press("Space")
        opacity = page.locator("#annotation-opacity")
        pixel = "c => Array.from(c.getContext('2d').getImageData(8, 8, 1, 1).data)"
        await opacity.press("End")
        self.assertEqual(await canvas.evaluate(pixel), [0, 166, 156, 255])
        export = page.locator("#annotation-export")
        async with page.expect_download() as solid:
            await export.click()
        await opacity.press("Home")
        self.assertEqual(await canvas.evaluate(pixel), [0, 0, 0, 0])
        async with page.expect_download() as hidden:
            await export.click()
        self.assertEqual(
            Path(await (await solid.value).path()).read_bytes(),
            Path(await (await hidden.value).path()).read_bytes(),
        )

    async def check_stroke_replay(self, page):
        canvas = page.locator("#annotation canvas")
        tool = page.locator("#annotation-tool")
        diameter = page.locator("#annotation-width")

        async def export_mask():
            async with page.expect_download() as downloading:
                await page.locator("#annotation-export").click()
            return Path(await (await downloading.value).path()).read_bytes()

        async def drag(points):
            await canvas.scroll_into_view_if_needed()
            bounds = await canvas.bounding_box()
            for index, (x, y) in enumerate(points):
                await page.mouse.move(
                    bounds["x"] + (x + 0.5) * bounds["width"] / 192,
                    bounds["y"] + (y + 0.5) * bounds["height"] / 128,
                )
                if index == 0:
                    await page.mouse.down()
            await page.mouse.up()

        await diameter.fill("2")
        await drag([(4, 4), (12, 5), (4, 5)])
        painted = await export_mask()
        await tool.select_option("erase")
        self.assertEqual(await export_mask(), painted)
        # Erase an angled stroke inside a solid foreground disk.
        await tool.select_option("brush")
        await diameter.fill("30")
        await drag([(51, 49)])
        disk = await export_mask()
        await tool.select_option("erase")
        await diameter.fill("2")
        await drag([(48, 48), (56, 49), (48, 49)])
        erased = await export_mask()
        self.assertNotEqual(erased, disk)
        await tool.select_option("brush")
        self.assertEqual(await export_mask(), erased)
        await drag([(110, 75)])
        self.assertNotEqual(await export_mask(), erased)
        await page.locator("#annotation-undo").click()
        self.assertEqual(await export_mask(), erased)

    async def check_annotation(self, page, port):
        await page.goto(f"http://alpha.localhost:{port}/workshop/annotate/")
        await self.check_mask_opacity(page)
        await page.locator("#annotation-sample").click()
        await self.check_stroke_replay(page)
        await page.locator("#annotation-sample").click()
        await expect(page.locator("#annotation-opacity")).to_have_value("52")
        canvas = page.locator("#annotation canvas")
        await page.locator("#annotation-tool").select_option("region")
        await canvas.click(position={"x": 61, "y": 42})
        await expect(page.locator("#region-accept")).to_be_enabled()
        await expect(page.locator("#annotation-export")).to_be_disabled()
        self.assertGreater(int((await page.locator("#region-area").inner_text()).split()[0]), 100)
        await page.locator("#region-tolerance").fill("255")
        await expect(page.locator("#region-area")).to_have_text("24 576 px")
        await page.locator("#region-tolerance").fill("0")
        await expect(page.locator("#region-accept")).to_be_enabled()
        await page.locator("#region-accept").click()
        async with page.expect_download() as downloading:
            await page.locator("#annotation-export").click()
        mask = await downloading.value
        self.assertEqual(mask.suggested_filename, "sample.png")
        encoded = base64.b64encode(Path(await mask.path()).read_bytes()).decode("ascii")
        metrics = await page.evaluate(
            """async raw => {
            const image=new Image(); image.src="data:image/png;base64,"+raw; await image.decode();
            const c=document.createElement("canvas"); c.width=image.width; c.height=image.height;
            const ctx=c.getContext("2d"); ctx.drawImage(image,0,0);
            const pixels=ctx.getImageData(0,0,c.width,c.height).data;
            const levels=new Set();
            for(let i=0;i<pixels.length;i+=4){if(pixels[i]!==pixels[i+1]||pixels[i]!==pixels[i+2]||pixels[i+3]!==255) return null;levels.add(pixels[i]);}
            return [image.width,image.height,[...levels].sort((a,b)=>a-b),pixels[4*(42*c.width+61)],pixels[0]];
        }""",
            encoded,
        )
        self.assertEqual(metrics, [192, 128, [0, 255], 255, 0])
        await page.locator("#annotation-undo").click()
        dismiss = False
        page.on("dialog", lambda dialog: dialog.dismiss() if dismiss else dialog.accept())
        await page.locator("#annotation-mask").set_input_files(await mask.path())
        await expect(page.locator("#annotation [role=alert]")).to_be_empty()
        await page.locator("#annotation-tool").select_option("box")
        await canvas.focus()
        await page.keyboard.press("Space")
        await page.keyboard.press("ArrowRight")
        await page.keyboard.press("Space")
        await expect(page.locator("#annotation-count")).to_have_text("1")
        async with page.expect_download() as downloading:
            await page.locator("#annotation-boxes").click()
        boxes = await downloading.value
        row = Path(await boxes.path()).read_text().split()
        self.assertEqual(boxes.suggested_filename, "sample.txt")
        self.assertEqual(row[0], "0")
        self.assertAlmostEqual(float(row[3]), 2 / 192)
        await page.locator("#annotation-undo").click()
        await expect(page.locator("#annotation-count")).to_have_text("0")

        labels = page.locator("#annotation-labels")
        count = page.locator("#annotation-count")
        error = page.locator("#annotation [role=alert]")
        exported = Path(await boxes.path()).read_bytes()

        def label_file(content):
            return {"name": "sample.txt", "mimeType": "text/plain", "buffer": content}

        await labels.set_input_files(label_file(exported))
        await expect(count).to_have_text("1")
        async with page.expect_download() as downloading:
            await page.locator("#annotation-boxes").click()
        self.assertEqual(Path(await (await downloading.value).path()).read_bytes(), exported)

        # A full-image box and a fractional box touching the upper-left edge.
        edges = b"0 0.5 0.5 1 1\r\n0 0.00005 0.00005 0.0001 0.0001\r\n"
        await labels.set_input_files(label_file(edges))
        await expect(count).to_have_text("2")
        for line, invalid in enumerate(
            (b"1 .5 .5 .2 .2", b"0 .95 .5 .2 .2", b"0 NaN .5 .1 .1", b"0 .5 .5 0 .1"), 3
        ):
            await labels.set_input_files(label_file(edges + b"\n" * (line - 3) + invalid))
            await expect(error).to_contain_text(f"ligne {line}")
            await expect(count).to_have_text("2")
        async with page.expect_download() as downloading:
            await page.locator("#annotation-boxes").click()
        after_error = Path(await (await downloading.value).path()).read_bytes()
        self.assertEqual(after_error.splitlines(), edges.splitlines())
        async with page.expect_download() as downloading:
            await page.locator("#annotation-export").click()
        self.assertEqual(
            Path(await (await downloading.value).path()).read_bytes(),
            Path(await mask.path()).read_bytes(),
        )

        await labels.set_input_files(label_file(b""))
        await expect(count).to_have_text("0")
        await expect(error).to_be_empty()
        await page.locator("#annotation-undo").click()
        await expect(count).to_have_text("2")
        dismiss = True
        async with page.expect_event("dialog"):
            await labels.set_input_files(label_file(b""))
        await expect(count).to_have_text("2")
        # Refusing to replace an edited image leaves its label picker available.
        source = page.locator("#annotation-source")
        png = {
            "name": "new.png",
            "mimeType": "image/png",
            "buffer": Path(await mask.path()).read_bytes(),
        }
        async with page.expect_event("dialog"):
            await source.set_input_files(png)
        await expect(labels).to_be_enabled()
        await expect(count).to_have_text("2")
        dismiss = False
        await self.check_annotation_file_race(page, png)
        await self.check_single_box_removal(page, png)
        async with await page.context.browser.new_context(
            storage_state=await page.context.storage_state(), has_touch=True, locale="fr"
        ) as touch_context:
            touch_page = await touch_context.new_page()
            await touch_page.goto(f"http://alpha.localhost:{port}/workshop/annotate/")
            await self.check_box_corners(touch_page)

    async def check_box_corners(self, page):
        tool = page.locator("#annotation-tool")
        canvas = page.locator("#annotation canvas")
        status = page.locator("#annotation-corner-status")
        cancel = page.locator("#annotation-cancel-box")
        count = page.locator("#annotation-count")
        boxes = page.locator("#annotation-boxes")
        first = {"x": 20, "y": 17}
        opposite = {"x": 52, "y": 38}

        async def screen_point(pixel):
            await canvas.scroll_into_view_if_needed()
            bounds = await canvas.bounding_box()
            # Chrome reports integer click positions. Pick a screen pixel inside the
            # same image pixel even after the corner controls move the canvas.
            return (
                math.ceil(bounds["x"] + pixel["x"] * bounds["width"] / 192),
                math.ceil(bounds["y"] + pixel["y"] * bounds["height"] / 128),
            )

        async def export_box():
            async with page.expect_download() as downloading:
                await boxes.click()
            return Path(await (await downloading.value).path()).read_bytes()

        page.on("dialog", lambda dialog: dialog.accept())
        await page.locator("#annotation-sample").click()
        await tool.select_option("box")
        await page.mouse.move(*await screen_point(first))
        await page.mouse.down()
        await page.mouse.move(*await screen_point(opposite))
        await page.mouse.up()
        await expect(count).to_have_text("1")
        dragged = await export_box()
        await page.locator("#annotation-undo").click()

        await tool.select_option("box-corners")
        for action in (page.mouse.click, page.touchscreen.tap):
            await action(*await screen_point(first))
            await expect(count).to_have_text("0")
            await expect(status).to_contain_text("coin opposé")
            await expect(boxes).to_be_disabled()
            await action(*await screen_point(opposite))
            await expect(count).to_have_text("1")
            self.assertEqual(await export_box(), dragged)
            await page.locator("#annotation-undo").click()

        # A partial box can be cancelled by touch, by Escape, or by changing image.
        await canvas.tap(position=first)
        await cancel.tap()
        await expect(canvas).to_be_focused()
        await canvas.tap(position=first)
        await canvas.press("Escape")
        await expect(cancel).to_be_disabled()
        await canvas.click(position=first)
        await page.locator("#annotation-sample").click()
        await expect(count).to_have_text("0")
        await expect(status).to_contain_text("premier coin")

        # Finishing a pointer-started box with Space preserves a single image pixel.
        await canvas.tap(position=first)
        await canvas.press("Space")
        await expect(count).to_have_text("1")
        _, _, _, width, height = (await export_box()).split()
        self.assertAlmostEqual(float(width), 1 / 192)
        self.assertAlmostEqual(float(height), 1 / 128)

    async def check_single_box_removal(self, page, png):
        async def export(control):
            async with page.expect_download() as downloading:
                await page.locator("#annotation-" + control).click()
            return Path(await (await downloading.value).path()).read_bytes()

        canvas = page.locator("#annotation canvas")
        count = page.locator("#annotation-count")
        number = page.locator("#annotation-box-number")
        remove = page.locator("#annotation-remove-box")
        undo = page.locator("#annotation-undo")
        await page.locator("#annotation-sample").click()
        await expect(number).to_be_disabled()
        first = b"0 0.5000 0.5000 .250 .250\n"
        second = b"0 .5 .5 .2500 .2500\n"
        await page.locator("#annotation-labels").set_input_files(
            {"name": "sample.txt", "mimeType": "text/plain", "buffer": first + second}
        )
        await expect(count).to_have_text("2")
        await page.locator("#annotation-tool").select_option("box")
        await canvas.focus()
        await canvas.press("Space")
        await canvas.press("ArrowRight")
        await canvas.press("Space")
        await expect(count).to_have_text("3")
        rows = await export("boxes")
        self.assertTrue(rows.startswith(first + second))
        await page.locator("#annotation-tool").select_option("brush")
        await canvas.press("Space")
        painted = await export("export")
        await number.focus()
        plain = await canvas.evaluate("c => c.toDataURL()")
        await number.fill("1")
        self.assertNotEqual(await canvas.evaluate("c => c.toDataURL()"), plain)
        await number.press("ArrowUp")
        await expect(number).to_have_value("2")
        await number.press("ArrowDown")
        await number.press("Tab")
        await expect(remove).to_be_focused()
        await remove.press("Space")
        await expect(count).to_have_text("2")
        await expect(remove).to_be_disabled()
        self.assertEqual(await export("boxes"), rows.removeprefix(first))
        self.assertEqual(await export("export"), painted)
        await undo.click()
        await expect(number).to_have_value("1")
        self.assertEqual(await export("boxes"), rows)
        await number.fill("3")
        await remove.click()
        self.assertEqual(await export("boxes"), first + second)
        # Replacing the painted mask preserves the independent box removal history.
        await page.locator("#annotation-mask").set_input_files(png)
        await page.wait_for_function(
            """() => document.querySelector('#annotation canvas').getContext('2d')
            .getImageData(61, 42, 1, 1).data[0] < 130"""
        )
        await undo.click()
        self.assertEqual(await export("boxes"), rows)
        self.assertEqual(await export("export"), png["buffer"])
        await page.locator("#annotation-sample").click()
        await expect(count).to_have_text("0")
        await expect(number).to_be_disabled()

    async def check_annotation_file_race(self, page, png):
        # Hold reads until explicitly released, regardless of filesystem speed.
        await page.evaluate("""() => {
            const readText = File.prototype.text;
            File.prototype.text = function () {
                if (this.name === "old.txt")
                    return new Promise(resolve => window.finishLabels = () => resolve(""));
                return readText.call(this);
            };
            const decode = window.createImageBitmap;
            window.decodes = {};
            window.createImageBitmap = (file, ...options) => file.name.startsWith("delayed-")
                ? new Promise((resolve, reject) => {
                    window.decodes[file.name] = () => reject(new Error("local decode failed"));
                })
                : decode(file, ...options);
        }""")
        labels = page.locator("#annotation-labels")
        count = page.locator("#annotation-count")
        source = page.locator("#annotation-source")
        error = page.locator("#annotation [role=alert]")
        await labels.set_input_files({"name": "old.txt", "mimeType": "text/plain", "buffer": b""})
        await page.wait_for_function("() => typeof window.finishLabels === 'function'")
        canvas = page.locator("#annotation canvas")
        await canvas.scroll_into_view_if_needed()
        bounds = await canvas.bounding_box()
        x, y = bounds["x"] + 20, bounds["y"] + 20
        await page.mouse.move(x, y)
        await page.mouse.down()
        await page.mouse.move(x + 4, y + 4)
        await source.set_input_files(png | {"name": "delayed-first.png"})
        await page.wait_for_function("() => 'delayed-first.png' in window.decodes")
        await expect(labels).to_be_disabled()
        # The in-flight drag ends at its last sampled point. Events during loading
        # must neither extend that box nor start another one on the old canvas.
        await page.mouse.move(x + 15, y + 15)
        await page.mouse.up()
        await page.mouse.click(x, y)
        await canvas.evaluate("el => el.focus()")
        await expect(canvas).not_to_be_focused()
        await page.keyboard.press("Space")
        await page.keyboard.press("Space")
        await page.evaluate("window.finishLabels()")
        await expect(count).to_have_text("3")

        await source.set_input_files(png | {"name": "delayed-next.png"})
        await page.wait_for_function("() => 'delayed-next.png' in window.decodes")
        await page.evaluate("window.decodes['delayed-first.png']()")
        await expect(labels).to_be_disabled()
        await expect(error).to_be_empty()
        await page.evaluate("window.decodes['delayed-next.png']()")
        await expect(labels).to_be_enabled()
        await expect(error).not_to_be_empty()
        await expect(count).to_have_text("3")
        await canvas.click(position={"x": 20, "y": 20})
        await expect(count).to_have_text("4")

        await source.set_input_files(png)
        await expect(count).to_have_text("0")
        await expect(labels).to_be_enabled()
        await expect(error).to_be_empty()

    async def check_mask_comparison(self, page, port):
        await page.goto(f"http://alpha.localhost:{port}/workshop/annotate/")

        async def png(name, values):
            encoded = await page.evaluate(
                """values => {
                    const c = document.createElement('canvas');
                    c.width = values.length; c.height = 1;
                    const ctx = c.getContext('2d');
                    values.forEach((v, x) => {
                        ctx.fillStyle = typeof v === 'string' ? v : 'rgb(' + v + ',' + v + ',' + v + ')';
                        ctx.fillRect(x, 0, 1, 1);
                    });
                    return c.toDataURL('image/png').split(',')[1];
                }""",
                values,
            )
            return {"name": name, "mimeType": "image/png", "buffer": base64.b64decode(encoded)}

        work = await png("work.png", [1, 255, 0, 0])
        other = await png("other.png", [0, 255, 0, 255])
        empty = await png("empty.png", [0, 0, 0, 0])
        source = page.locator("#annotation-source")
        await source.set_input_files(empty)
        await expect(page.locator("#annotation-size")).to_have_text("4 × 1 px")
        await page.locator("#annotation-mask").set_input_files(work)
        await page.wait_for_function(
            "() => document.querySelector('#annotation canvas').getContext('2d')"
            ".getImageData(0,0,1,1).data[1] > 50"
        )
        await page.locator("#annotation-labels").set_input_files(
            {"name": "boxes.txt", "mimeType": "text/plain", "buffer": b"0 .5 .5 1 1"}
        )
        await expect(page.locator("#annotation-count")).to_have_text("1")

        async def exported_mask():
            async with page.expect_download() as downloading:
                await page.locator("#annotation-export").click()
            return Path(await (await downloading.value).path()).read_bytes()

        before = await exported_mask()
        compare_file = page.locator("#annotation-comparison")
        await page.locator("details").filter(has=compare_file).locator("summary").click()
        await compare_file.set_input_files(other)
        results = page.locator("#annotation-comparison-results")
        agreement = results.locator("#annotation-agreement")
        values = results.locator("dd")
        await expect(values).to_have_text(["2", "2", "1", "1", "1", "0,5"])
        await expect(agreement).to_have_text("Les régions tracées se recouvrent en partie.")
        await compare_file.set_input_files(work)
        await expect(agreement).to_have_text(
            "Les deux masques couvrent exactement les mêmes pixels."
        )
        await compare_file.set_input_files(empty)
        await expect(agreement).to_have_text("Seul le masque de travail contient une région.")
        await compare_file.set_input_files(await png("disjoint.png", [0, 0, 255, 0]))
        await expect(agreement).to_have_text(
            "Les deux masques contiennent une région sans aucun pixel commun. Vérifiez l’image et son orientation."
        )
        await expect(page.locator("#annotation-dice")).to_have_text("0")
        await compare_file.set_input_files(other)
        await expect(agreement).to_have_text("Les régions tracées se recouvrent en partie.")
        self.assertEqual(await exported_mask(), before)
        # Comparing did not add an undo entry, so undo removes the imported box.
        await page.locator("#annotation-undo").click()
        await expect(page.locator("#annotation-count")).to_have_text("0")
        await expect(results).to_be_visible()
        await page.locator("#annotation-tool").select_option("erase")
        await page.locator("#annotation-width").fill("20")
        await page.locator("#annotation canvas").focus()
        await page.keyboard.press("Space")
        await expect(results).to_be_hidden()
        await expect(page.locator("#annotation-comparison-stale")).to_be_visible()
        await page.locator("#annotation-compare").click()
        await expect(values).to_have_text(["0", "2", "0", "0", "2", "0"])
        await expect(agreement).to_have_text("Seul le masque de comparaison contient une région.")
        await compare_file.set_input_files(empty)
        await expect(agreement).to_have_text(
            "Les deux masques sont vides. Vérifiez que les deux lectures ont été effectuées."
        )
        await expect(values).to_have_text(
            ["0", "0", "0", "0", "0", "Indéfini (les deux masques sont vides)"]
        )
        await compare_file.set_input_files(await png("wrong.png", [0, 0]))
        await expect(page.locator("#annotation [role=alert]")).to_contain_text("dimensions")
        for color in ("red", "transparent"):
            await compare_file.set_input_files(await png("color.png", [color, 0, 0, 0]))
            await expect(page.locator("#annotation [role=alert]")).to_contain_text("opaques")
        await expect(results).to_be_visible()
        await expect(page.locator("#annotation-comparison-name")).to_have_text("empty.png")
        await expect(page.locator("#annotation-dice")).to_contain_text("Indéfini")
        # A four-pixel grayscale PNG with 16-bit samples 0, 1, 255 and 65535.
        high_depth = {
            "name": "high-depth.png",
            "mimeType": "image/png",
            "buffer": base64.b64decode(
                "iVBORw0KGgoAAAANSUhEUgAAAAQAAAABEAAAAACMx4xSAAAAEUlEQVR4nGNgYGBgZPj//z8ABggC/8c8YAwAAAAASUVORK5CYII="
            ),
        }
        await compare_file.set_input_files(high_depth)
        await expect(page.locator("#annotation [role=alert]")).to_contain_text("16 bits")
        await expect(page.locator("#annotation-comparison-name")).to_have_text("empty.png")
        await page.locator("#annotation-mask").set_input_files(high_depth)
        await expect(page.locator("#annotation [role=alert]")).to_contain_text("16 bits")
        await page.locator("#annotation-undo").click()
        self.assertEqual(await exported_mask(), before)
        await compare_file.set_input_files(other)
        await expect(values).to_have_text(["2", "2", "1", "1", "1", "0,5"])
        await page.evaluate("""() => {
            const decode = window.createImageBitmap;
            window.createImageBitmap = (file, ...options) => file.name === 'slow.png'
              ? new Promise(resolve => {
                  window.finishComparison = () => decode(file, ...options).then(bitmap => {
                      resolve(bitmap); return new Promise(done => setTimeout(done, 0));
                  });
              }) : decode(file, ...options);
        }""")
        await compare_file.set_input_files(other | {"name": "slow.png"})
        await page.wait_for_function("() => typeof window.finishComparison === 'function'")
        async with page.expect_download():
            await page.locator("#annotation-boxes").click()
        await page.locator("#annotation-sample").click()
        await page.evaluate("window.finishComparison()")
        await expect(results).to_be_hidden()
        await expect(page.locator("#annotation-compare")).to_be_disabled()
        await source.set_input_files(high_depth)
        await expect(page.locator("#annotation-size")).to_have_text("4 × 1 px")
        # A near-perfect overlap and a one-pixel overlap must not display as perfect or zero.
        await source.set_input_files(await png("strip.png", [0] * 4096))
        await expect(page.locator("#annotation-size")).to_have_text("4096 × 1 px")
        await page.locator("#annotation-mask").set_input_files(
            await png("left.png", [255] * 2048 + [0] * 2048)
        )
        await page.wait_for_function(
            "() => document.querySelector('#annotation canvas').getContext('2d')"
            ".getImageData(0,0,1,1).data[1] > 50"
        )
        await compare_file.set_input_files(await png("shorter.png", [255] * 2047 + [0] * 2049))
        await expect(page.locator("#annotation-dice")).to_have_text(">0,999")
        await expect(agreement).to_have_text("Les régions tracées se recouvrent en partie.")
        await compare_file.set_input_files(await png("right.png", [0] * 2047 + [255] * 2049))
        await expect(page.locator("#annotation-dice")).to_have_text("<0,001")
        await expect(agreement).to_have_text("Les régions tracées se recouvrent en partie.")

    async def check_presenters(self, page, port):
        await page.goto(f"http://alpha.localhost:{port}/modeles/")
        await self.check_secondary_button_contrast(page)
        select = page.locator("#presenter-choice")
        self.assertEqual(await select.locator("option").count(), 8)
        for person in ("nora", "malik", "lin", "asha", "amara", "youssef", "salma"):
            await select.select_option(person)
            await page.locator("#presenter form button").click()
            await expect(page.locator("#presenter")).to_have_attribute("data-current", person)
            await expect(page.locator("#presenter canvas")).to_be_visible()
            angle = page.locator("#presenter input[type=range]")
            await angle.fill("90")
            await angle.fill("0")
        await page.reload()
        await expect(select).to_have_value("salma")
        await page.emulate_media(reduced_motion="reduce")
        await expect(page.locator("#presenter canvas")).to_be_hidden()
        await select.select_option("none")
        await page.locator("#presenter form button").click()
        await expect(page.locator(".presenter-stage")).to_be_hidden()

    async def check_secondary_button_contrast(self, page):
        def luminance(rgb):
            channels = [int(value) / 255 for value in re.findall(r"\d+", rgb)]
            linear = [v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in channels]
            return sum(w * v for w, v in zip((0.2126, 0.7152, 0.0722), linear, strict=True))

        def contrast(first, second):
            darker, lighter = sorted((luminance(first), luminance(second)))
            return (lighter + 0.05) / (darker + 0.05)

        for selector in ("#presenter form button", ".topbar .language button"):
            button = page.locator(selector)
            await page.mouse.move(0, 0)
            for state in ("rest", "hover"):
                with self.subTest(selector=selector, state=state):
                    if state == "hover":
                        await button.hover()
                    text, background, border = await button.evaluate("""button => {
                        const style = getComputedStyle(button);
                        let surface = button;
                        while (getComputedStyle(surface).backgroundColor === "rgba(0, 0, 0, 0)") {
                            surface = surface.parentElement;
                        }
                        return [style.color, getComputedStyle(surface).backgroundColor, style.borderTopColor];
                    }""")
                    self.assertGreaterEqual(contrast(text, background), 4.5)
                    self.assertGreaterEqual(contrast(border, background), 3)

    async def check_keyboard_navigation(self, page, port):
        with override("fr"):
            label = gettext("Skip to main content")
        for path, first_control in (("/workshop/", ".page-heading a"), ("/modeles/", "summary")):
            await page.goto(f"http://alpha.localhost:{port}{path}")
            skip = page.get_by_role("link", name=label, exact=True)
            main = page.get_by_role("main")
            await page.keyboard.press("Tab")
            await expect(skip).to_be_focused()
            await expect(skip).to_be_in_viewport(ratio=1)
            await page.keyboard.press("Enter")
            await expect(main).to_be_focused()
            await page.keyboard.press("Tab")
            await expect(main.locator(first_control).first).to_be_focused()
        for code, name in (
            ("en", "English"),
            ("fr", "français"),
            ("nl", "Nederlands"),
            ("de", "Deutsch"),
        ):
            option = page.locator(f'#site-language option[value="{code}"]')
            await expect(option).to_have_attribute("lang", code)
            await expect(option).to_have_text(name)

    async def check_private_sources(self, page, port):
        hospital = await Client.objects.aget(schema_name="alpha")
        base = await KnowledgeBase.objects.acreate(
            tenant=hospital, owner_id=hospital.owner_id, name="Protocoles de test", scope="personal"
        )
        key_dir = Path(self.enterContext(TemporaryDirectory()))
        self.enterContext(
            override_settings(
                MEDICAL_KEYRING=str(provision(key_dir, [str(hospital.pk)])), WORKSPACE_QDRANT_URL=""
            )
        )
        self.enterContext(patch.object(record_keys, "kms_client", return_value=FixtureKMS(key_dir)))
        for i in range(21):
            await sync_to_async(workspace_search.store_document)(
                base, f"Guide {i:02}", "Premier passage.\n\nDeuxième passage."
            )
        await self.check_private_search_correction(page, port, base)
        inventory = f"http://alpha.localhost:{port}/modeles/bases/{base.pk}/"
        await page.goto(inventory)
        settings_panel = page.locator("details").filter(
            has=page.locator('button[value="settings"]')
        )
        await settings_panel.locator("summary").click()
        name = settings_panel.get_by_role("textbox")
        await name.fill("   ")
        await settings_panel.locator('button[value="settings"]').click()
        summary = page.locator('section[aria-labelledby="settings-errors-title"]')
        await expect(summary).to_be_focused()
        await expect(name).to_be_visible()
        await page.keyboard.press("Tab")
        await expect(summary.get_by_role("link")).to_be_focused()
        await page.keyboard.press("Enter")
        await expect(name).to_be_focused()
        await name.fill("Protocoles corrigés")
        await settings_panel.locator('button[value="settings"]').click()
        await expect(page.get_by_role("heading", name="Protocoles corrigés")).to_be_visible()
        await expect(summary).to_have_count(0)
        await page.get_by_label("Format de la source").select_option("text")
        await page.get_by_role("button", name="Filtrer les sources").click()
        await expect(page.get_by_role("link", name="Guide 20", exact=True)).to_have_count(0)
        await page.get_by_role("link", name="Page suivante").click()
        await expect(page.get_by_label("Format de la source")).to_have_value("text")
        guide = page.get_by_role("link", name="Guide 20", exact=True)
        await expect(guide).to_be_visible()
        inventory_page = page.url
        await guide.click()
        notice = page.url
        await page.get_by_role("link", name="Passage 2", exact=True).click()
        await expect(page).to_have_url(f"{notice}#passage-2")
        await expect(page.locator("p:target")).to_contain_text("Deuxième passage.")
        await page.goto(inventory_page)
        withdraw = (
            page.get_by_role("listitem")
            .filter(has=guide)
            .get_by_role("link", name="Retirer la source")
        )
        await withdraw.click()
        await expect(page.get_by_text("Guide 20", exact=True)).to_be_visible()
        await page.get_by_role("link", name="Annuler").click()
        await expect(page).to_have_url(inventory_page)
        await expect(guide).to_be_visible()
        await withdraw.click()
        await page.get_by_role("button", name="Confirmer le retrait").click()
        await expect(guide).to_have_count(0)
        await expect(page.get_by_role("link", name="Guide 00", exact=True)).to_be_visible()
        await expect(page.get_by_label("Format de la source")).to_have_value("text")

    async def check_private_search_correction(self, page, port, base):
        await page.goto(f"http://alpha.localhost:{port}/modeles/")
        question = page.get_by_label("Question de recherche privée")
        selected_base = page.get_by_label("Base de connaissances", exact=True)
        search = page.get_by_role("button", name="Rechercher", exact=True)
        response = httpx.Response(
            200, json={}, request=httpx.Request("POST", "http://knowledge/recommend")
        )
        with patch("website.catalogue_client.AsyncClient.post", return_value=response) as recommend:
            await question.fill("Premier passage")
            await search.press("Enter")
            await expect(selected_base).to_be_focused()
            await expect(selected_base).to_have_accessible_description(
                re.compile("Sélectionnez une base")
            )
            await expect(question).to_have_value("")
            await selected_base.select_option(str(base.pk))
            await search.press("Enter")
            await expect(question).to_be_focused()
            await expect(question).to_have_accessible_description(
                re.compile("Saisissez une question privée")
            )
            await expect(selected_base).to_have_value(str(base.pk))
            recommend.assert_not_awaited()
            await question.fill("Premier passage")
            await search.press("Enter")
            await expect(
                page.get_by_role("heading", name=f"Réponse de {base.name}")
            ).to_be_visible()
            await expect(page.get_by_role("blockquote").first).to_contain_text("Premier passage")
            recommend.assert_awaited_once()

    async def check_stalled_refresh(self, browser, authenticated_context, port):
        workshop = f"http://alpha.localhost:{port}/workshop/"
        poll = f"{workshop}progress/?capacity=1"
        requests = []

        async def hold_alternate_requests(route):
            requests.append(route)
            if len(requests) % 2 == 0:
                await route.continue_()

        async with await browser.new_context(
            storage_state=await authenticated_context.storage_state(), locale="fr"
        ) as context:
            page = await context.new_page()
            await page.clock.install(time="2026-01-01T10:00:00Z")
            await page.clock.pause_at("2026-01-01T10:01:00Z")
            await page.route(poll, hold_alternate_requests)
            await page.goto(workshop)
            status = page.locator("#refresh-status")
            toggle = page.locator("#refresh-toggle")
            async with page.expect_request(poll):
                await page.clock.fast_forward(1500)
            await page.clock.fast_forward(29_999)
            await expect(status).to_be_empty()
            await page.clock.fast_forward(1)
            await expect(status).to_have_text(await status.get_attribute("data-interrupted"))
            await requests[0].fulfill(json={"jobs": []})
            async with page.expect_response(poll):
                await page.clock.fast_forward(3000)
            await expect(status).to_have_text(await status.get_attribute("data-restored"))

            async with page.expect_request(poll):
                await page.clock.fast_forward(3000)
            await toggle.press("Enter")
            paused_status = await status.text_content()
            previous_jobs = await page.locator("#job-list").inner_text()
            await requests[2].fulfill(json={"jobs": [{"task": "Stale result", "label": "Old"}]})
            await page.clock.fast_forward(60_000)
            self.assertEqual(len(requests), 3)
            await expect(status).to_have_text(paused_status)
            self.assertEqual(await page.locator("#job-list").inner_text(), previous_jobs)
            async with page.expect_response(poll):
                await toggle.press("Enter")
            await expect(status).to_have_text(await status.get_attribute("data-restored"))
            self.assertEqual(len(requests), 4)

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
        await expect(page.locator("#refresh-status")).to_be_empty()
        self.assertEqual(navigations, [])
