"""Defensive failure cases for the hospital release boundary."""

import base64
import json
import os
import stat
import struct
import subprocess
import sys
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from pathlib import Path
from unittest.mock import Mock, patch

import torch
from PIL import Image
from review_fixtures import SITES, segmentation_policies

from workshop_ml import release, training
from workshop_ml import secure_protocol as protocol
from workshop_ml import secure_round as rounds
from workshop_ml.federation import dataset_at_site
from workshop_ml.quality_data import file_hash, metadata, segmentation_inventory


class SecureAggregationTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        torch.manual_seed(42)
        self.model = torch.nn.Conv2d(3, 1, 1)
        entries = []
        for site in SITES:
            p = self.root / site
            p.mkdir()
            Image.new("L", (32, 32), 128).save(p / "image.png")
            Image.new("L", (32, 32), 255).save(p / "mask.png")
            (p / "manifest.json").write_text(
                json.dumps({"cases": [{"image": "image.png", "mask": "mask.png"}]})
            )
            protocol.crypto("identity", p / "signing.key", p / "signing.pub")
            entries.append(
                (
                    site,
                    p / "signing.pub",
                    self.root / "review" / site / "v1/unet-resnet18/policy.json",
                )
            )
        with patch.dict(os.environ):
            self.parent = segmentation_policies(self.root, self.model)
        protocol.enroll(self.root / "roster", "study", self.parent, "v1", entries)
        self.roster = protocol.roster(self.root / "roster")
        self.enterContext(
            patch.dict(
                os.environ,
                {"QUALITY_AUDIT_DB": str(self.root / "audit"), "MLFLOW_TRACKING_URI": ""},
            )
        )
        self.enterContext(
            patch.object(training, "network", side_effect=lambda *_: torch.nn.Conv2d(3, 1, 1))
        )

    def session(self, local):
        return protocol.Exchange(
            self.roster,
            1,
            file_hash(self.parent),
            self.root / "published",
            self.root / local,
            timeout=12,
        )

    def test_invalid_signature_quarantines_release_and_journals_alert(self):
        x = self.session("signatures")
        x.announce("alpha", self.root / "alpha/signing.key", "release", {"model": "a" * 64})
        record = x.public / "alpha.release.json"
        signed = json.loads(record.read_bytes())
        signature = bytearray(base64.b64decode(signed["signature"]))
        signature[0] ^= 1
        signed["signature"] = base64.b64encode(signature).decode()
        record.write_bytes(protocol.canonical(signed))
        job = dict(
            id="synthetic",
            study="study",
            attempt=1,
            round=1,
            profile=rounds.PROFILE,
            policy="v1",
            origin="alpha",
            aggregate=False,
            dataset="federation",
            previous_policies={},
            candidate="frozen",
            parent_model=None,
            contributions=[],
            task="federated",
            lease="one",
        )
        portal = Mock()
        portal.post.return_value.json.return_value = {"job": job}
        with (
            patch.dict(
                os.environ,
                FHE_ROSTER=str(self.root / "roster"),
                FHE_PUBLIC_EXCHANGE=str(x.public.parent),
            ),
            patch.object(
                release,
                "download",
                side_effect=lambda _, url, path: path.write_bytes(self.parent.read_bytes()),
            ),
        ):
            self.assertTrue(release.poll(portal, Mock()))
        posted = portal.post.call_args.kwargs["json"]["report"]
        self.assertEqual(posted["decision"], "quarantine")
        self.assertEqual(posted["digest"], file_hash(self.parent))
        self.assertEqual(set(posted["sites"]), set(SITES))
        self.assertTrue(
            all(s["reasons"] == ["invalid_secure_release"] for s in posted["sites"].values())
        )
        from workshop_ml.quality_audit import connect

        with closing(connect()) as db:
            row = db.execute("SELECT payload, delivered FROM alerts").fetchone()
            self.assertEqual(json.loads(row[0])["report"], posted)
            self.assertEqual(row[1], 0)

        with patch.object(
            subprocess, "run", side_effect=subprocess.CalledProcessError(1, ["aimer-fhe"])
        ):
            with self.assertRaises(subprocess.CalledProcessError):
                x.read(record, "alpha", "release")
        for malformed in ([], {"message": {}, "signature": ""}):
            record.write_bytes(protocol.canonical(malformed))
            with self.assertRaises(ValueError):
                x.read(record, "alpha", "release")

    @unittest.skipUnless(os.name == "posix", "POSIX shared group permissions")
    def test_published_records_are_readable_by_the_enrolled_exchange_group(self):
        source = self.root / "sample"
        source.write_bytes(b"synthetic contribution")
        for directory, expected_mode in (("restricted", 0o600), ("group", 0o640)):
            parent = self.root / directory
            parent.mkdir()
            parent.chmod(0o2770 if directory == "group" else 0o700)
            target = parent / "record"
            protocol.publish(source, target)
            self.assertEqual(stat.S_IMODE(target.stat().st_mode), expected_mode)
            self.assertEqual(target.read_bytes(), source.read_bytes())

    def test_vote_requires_a_consistent_three_site_manifest(self):
        x = self.session("votes")
        base = {
            "samples": 1,
            "candidate": "1" * 64,
            "cipher": "2" * 64,
            "reviews": "3" * 64,
            "key": "4" * 64,
        }
        cases = [
            ({"samples": True}, "sample count"),
            ({"samples": 1_000_001}, "sample count"),
            ({"cipher": "unexpected"}, "binding"),
            ({"key": "7" * 64}, "disagree"),
            ({"reviews": "8" * 64}, "disagree"),
            ({}, "Duplicate"),
        ]
        for change, reason in cases:
            updates = [base, base, {**base, **change}]
            with (
                self.subTest(change=change),
                patch.object(x, "signed", side_effect=updates),
                self.assertRaisesRegex(ValueError, reason),
            ):
                x.transcript()
        with (
            patch.object(
                x,
                "signed",
                side_effect=[{"model": "7" * 64, "transcript": str(i) * 64} for i in range(3)],
            ),
            self.assertRaisesRegex(ValueError, "signatures"),
        ):
            rounds.approved_model(x, "0" * 64)
        with (
            patch.object(x, "signed", return_value={"share": "8" * 64}),
            patch.object(x, "get", return_value=x.seed),
            self.assertRaisesRegex(ValueError, "Repeated"),
        ):
            x.collective()

    def test_corrupted_public_storage_and_invalid_enrollment_are_refused(self):
        x = self.session("storage")
        record = self.root / "record"
        record.write_bytes(b"synthetic release")
        destination = x.public / "record"
        protocol.publish(record, destination)
        protocol.publish(record, destination)
        record.write_bytes(b"different")
        with self.assertRaisesRegex(ValueError, "Conflicting"):
            protocol.publish(record, destination)
        checksum = x.put(record)
        (x.public / "blobs" / checksum).write_bytes(b"damaged")
        with self.assertRaisesRegex(ValueError, "integrity"):
            x.get(checksum)
        with self.assertRaisesRegex(ValueError, "Oversized"):
            protocol.small(record, 2)
        with self.assertRaisesRegex(ValueError, "Unexpected"):
            protocol.Exchange(
                self.roster, 2, file_hash(self.parent), self.root / "public", self.root / "invalid"
            )
        bad = self.root / "invalid.json"
        bad.write_bytes(protocol.canonical(dict(self.roster, rounds=False)))
        with self.assertRaisesRegex(ValueError, "roster"):
            protocol.roster(bad)
        x.announce("alpha", self.root / "alpha/signing.key", "consent", {"round": "same"})
        x.announce("alpha", self.root / "alpha/signing.key", "consent", {"round": "same"})

    def test_operator_identity_enrollment_and_unknown_reviewer(self):
        state = self.root / "new-hospital"
        with patch.object(sys, "argv", ["secure_round", "identity", str(state)]):
            rounds.main()
        self.assertEqual((state / "signing.pub").stat().st_size, 1952)
        command = [
            "secure_round",
            "enroll",
            str(self.root / "another.json"),
            "--study",
            "pilot",
            "--baseline",
            str(self.parent),
        ]
        for site in SITES:
            command.extend(
                [
                    "--hospital",
                    site,
                    str(self.root / site / "signing.pub"),
                    str(self.root / "review" / site / "v1/unet-resnet18/policy.json"),
                ]
            )
        with patch.object(sys, "argv", command):
            rounds.main()
        self.assertEqual(protocol.roster(self.root / "another.json")["study"], "pilot")
        with patch.object(sys, "argv", command[:-4]), self.assertRaises(SystemExit):
            rounds.main()
        with (
            patch.object(sys, "argv", ["secure_round", "peer"]),
            patch.dict(
                os.environ, {"FHE_ROSTER": str(self.root / "roster"), "REVIEW_SITE": "absent"}
            ),
            self.assertRaisesRegex(ValueError, "Unknown"),
        ):
            rounds.main()

    def test_trainer_checks_study_challenge_and_baseline_before_using_weights(self):
        import numpy as np

        env = {
            "FHE_ROSTER": str(self.root / "roster"),
            "FLOWER_BASELINE": str(self.parent),
            "HOSPITAL_HOST": "alpha.localhost",
            "FHE_PUBLIC_EXCHANGE": str(self.root / "public"),
            "FHE_SITE_INBOX": str(self.root / "inbox"),
        }
        with patch.dict(os.environ, env):
            with self.assertRaisesRegex(ValueError, "enrollment"):
                rounds.SecureClient("another-study")
            client = rounds.SecureClient("study")
            config = {
                "study": "study",
                "round": 1,
                "rounds": 1,
                "challenge": self.roster["nonce"] + ".1",
            }
            weights = [v.detach().numpy().copy() for v in self.model.parameters()]
            with self.assertRaisesRegex(ValueError, "round"):
                client.receive(self.model, weights, {**config, "round": 2})
            with self.assertRaisesRegex(ValueError, "baseline"):
                client.receive(self.model, [np.zeros_like(v) for v in weights], config)
            with self.assertRaisesRegex(ValueError, "final checkpoint"):
                client.save_result(self.root / "not-approved")
            self.parent.write_bytes(b"changed")
            with self.assertRaisesRegex(ValueError, "changed"):
                client.receive(self.model, weights, config)
            with self.assertRaisesRegex(ValueError, "changed"):
                client.submit(self.model, {}, 1)

    def test_round_restores_normalization_buffers_from_the_approved_checkpoint(self):
        from safetensors.torch import save_file

        model = torch.nn.BatchNorm2d(3)
        baseline = self.root / "normalization.safetensors"
        model.running_mean.fill_(2.5)
        model.num_batches_tracked.fill_(7)
        save_file(model.state_dict(), baseline)
        roster = self.roster | {"baseline": file_hash(baseline)}
        (self.root / "normalization.json").write_bytes(protocol.canonical(roster))
        with patch.dict(
            os.environ,
            {
                "FHE_ROSTER": str(self.root / "normalization.json"),
                "FLOWER_BASELINE": str(baseline),
                "HOSPITAL_HOST": "alpha.localhost",
                "FHE_PUBLIC_EXCHANGE": str(self.root / "public"),
                "FHE_SITE_INBOX": str(self.root / "inbox"),
            },
        ):
            client = rounds.SecureClient("study")
            model.running_mean.zero_()
            model.num_batches_tracked.zero_()
            client.receive(
                model,
                [param.detach().numpy().copy() for param in model.parameters()],
                {"study": "study", "round": 1, "rounds": 1, "challenge": roster["nonce"] + ".1"},
            )
        self.assertTrue(torch.equal(model.running_mean, torch.full((3,), 2.5)))
        self.assertEqual(model.num_batches_tracked.item(), 7)

    def test_pinned_signatures_replay_immutable_publication_and_missing_authority(self):
        x = self.session("local")
        key = self.root / "alpha/signing.key"
        x.announce("alpha", key, "consent", {"round": "approved"})
        self.assertEqual(x.signed("alpha", "consent"), {"round": "approved"})
        signed = x.public / "alpha.consent.json"
        with self.assertRaises(ValueError):
            x.read(signed, "beta", "consent")
        with self.assertRaises(ValueError):
            x.read(signed, "alpha", "release")
        with self.assertRaises(ValueError):
            x.announce("alpha", key, "consent", {"round": "different"})
        with self.assertRaises(ValueError):
            rounds.distinct_roots(self.root, self.root / "public")
        x.deadline = 0
        with self.assertRaises(TimeoutError):
            x.signed("gamma", "consent")
        with self.assertRaises(ValueError):
            x.get("../private")
        changed = {**self.roster, "nonce": "0" * 64}
        other = protocol.Exchange(
            changed, 1, file_hash(self.parent), self.root / "published", self.root / "second"
        )
        with self.assertRaises(ValueError):
            other.read(signed, "alpha", "consent")
        with self.assertRaises(ValueError):
            protocol.Exchange(
                self.roster, 1, "f" * 64, self.root / "published", self.root / "third"
            )
        altered = dict(self.roster, sites={s: self.roster["sites"]["alpha"] for s in SITES})
        bad = self.root / "bad-roster"
        bad.write_bytes(protocol.canonical(altered))
        with self.assertRaises(ValueError):
            protocol.roster(bad)

    def prepare_hospital_peers(self, *, mismatch=None):
        peers = []
        for site in SITES:
            x = self.session("scratch-" + site)
            inbox = self.root / ("inbox-" + site)
            destination = inbox / x.session / "candidate.safetensors"
            destination.parent.mkdir(parents=True)
            data = segmentation_inventory(dataset_at_site(self.root / site))
            if site == mismatch:
                data["fingerprint"] = "f" * 64
            training.save_model(
                self.model, destination, "resnet18", "unet", data["samples"], metadata(data)
            )
            peers.append(
                rounds.HospitalPeer(
                    x,
                    site,
                    self.root / site,
                    inbox,
                    self.root / "reviewers",
                    self.root / "review" / site,
                    self.parent,
                    self.model,
                )
            )
        return peers

    def assert_peer_veto(self, peers):
        with ThreadPoolExecutor(max_workers=3) as executor:
            futures = [executor.submit(peer.run) for peer in peers]
            for f in futures:
                with self.assertRaises(ValueError):
                    f.result(timeout=30)
        x = peers[0].x
        self.assertFalse(any(x.public.glob("*.consent.json")))
        self.assertFalse(any(x.public.glob("*.release.json")))
        self.assertFalse(any((self.root / "reviewers" / x.session).glob("*.partial.json")))

    def test_independent_weak_evidence_stops_the_encrypted_candidate_before_consent(self):
        # Exercise the signed private reviewer exchange with synthetic observations.
        peers = self.prepare_hospital_peers()
        independent_evaluation = rounds.evaluate

        def heldout_scores(context, candidate, parent, site, root):
            report = independent_evaluation(context, candidate, parent, site, root)
            if context["origin"] == "beta" and site in ("alpha", "gamma"):
                report["metrics"]["instrument.dice.reference"] = 0.875
                report["metrics"]["instrument.dice.candidate"] = 0.84375
                report["holdout_warnings"] = ["dice"]
            return report

        with patch.object(rounds, "evaluate", side_effect=heldout_scores):
            self.assert_peer_veto(peers)
        from workshop_ml.quality_audit import connect

        with closing(connect()) as db:
            reports = [
                json.loads(row[0])["report"] for row in db.execute("SELECT payload FROM alerts")
            ]
        self.assertTrue(
            any(
                "corroborated.dice" in site["reasons"]
                for report in reports
                for site in report["sites"].values()
            )
        )

    def test_signed_observations_on_different_candidates_do_not_combine(self):
        first, second, third = self.prepare_hospital_peers()
        candidates = [{"candidate": str(n) * 64, "samples": n} for n in (1, 2, 3)]
        binding = protocol.digest(candidates)
        # Position zero refers to the baseline. Each evaluator flags a different candidate.
        votes = {}
        for index, peer in enumerate((first, second, third), 1):
            votes[peer.site] = {
                "candidates": binding,
                "warnings": [["dice"] if i == index else [] for i in range(4)],
            }
        for peer in (second, third):
            peer.announce("review", votes[peer.site], private=True)
        local = [{"holdout_warnings": vote} for vote in votes[first.site]["warnings"]]
        self.assertEqual(first.review_candidates(candidates, local), protocol.digest(votes))
        self.assertFalse(any(first.x.public.glob("*.review.json")))
        self.assertFalse(any(first.x.public.glob("*.quarantine.json")))

    def test_unanimous_moderate_regression_vetoes_before_decryption(self):
        peers = self.prepare_hospital_peers()
        independent_evaluation = rounds.evaluate

        def heldout_scores(context, candidate, parent, site, root):
            report = independent_evaluation(context, candidate, parent, site, root)
            if context["origin"] == "beta":
                report["holdout_warnings"] = ["three_sites.dice"]
            return report

        with patch.object(rounds, "evaluate", side_effect=heldout_scores):
            self.assert_peer_veto(peers)
        from workshop_ml.quality_audit import connect

        with closing(connect()) as db:
            reports = (
                json.loads(row[0])["report"] for row in db.execute("SELECT payload FROM alerts")
            )
            self.assertTrue(
                any(
                    "corroborated.three_sites.dice" in site["reasons"]
                    for report in reports
                    for site in report["sites"].values()
                )
            )

    def test_one_poisoned_hospital_stops_all_three_before_opening_and_journals_alert(self):
        peers = self.prepare_hospital_peers(mismatch="beta")
        self.assert_peer_veto(peers)
        x = peers[0].x
        self.assertEqual(
            x.read(x.public / "beta.quarantine.json", "beta", "quarantine"),
            {"decision": "quarantine"},
        )
        from workshop_ml.quality_audit import connect

        with closing(connect()) as db:
            self.assertTrue(
                any("dataset_mismatch" in r[0] for r in db.execute("SELECT payload FROM alerts"))
            )
        with self.assertRaises(FileExistsError):
            peers[1].run()

    def test_mismatched_decrypted_numerator_range_and_dimension_are_rejected(self):
        opened = self.root / "opened"
        layout = rounds.layout(self.model)
        n = sum(p.numel() for p in layout.values())
        opened.write_bytes(struct.pack("<Q", n) + bytes(n * 8))
        with self.assertRaisesRegex(ValueError, "sum differs"):
            rounds.check_sum(
                self.parent, [self.parent] * 3, layout, [1] * 3, opened, self.root / "bad", [1] * 3
            )
        opened.write_bytes(struct.pack("<Q", n + 1))
        with self.assertRaisesRegex(ValueError, "length"):
            rounds.check_sum(
                self.parent, [self.parent] * 3, layout, [1] * 3, opened, self.root / "bad", [1] * 3
            )
        for value in (float("inf"), 33.0):
            with self.assertRaises(ValueError):
                rounds.fixed(torch.tensor([value]))
