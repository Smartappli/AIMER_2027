import math
from unittest.mock import patch

from django.test import SimpleTestCase, override_settings

from accounts.models import User

from . import workspace_embeddings
from . import workspace_search as search
from .libraries import DocumentForm
from .models import Client, KnowledgeBase


class KnowledgeUnitTests(SimpleTestCase):
    def test_tenant_ownership_transfer_changes_only_the_tenant_wide_manager(self):
        creator = User(pk=1)
        successor = User(pk=2)
        for scope in KnowledgeBase.Scope:
            with self.subTest(scope=scope):
                tenant = Client(owner=creator)
                base = KnowledgeBase(tenant=tenant, scope=scope, owner=creator)
                self.assertTrue(search.can_manage(base, creator, tenant))
                self.assertFalse(search.can_manage(base, successor, tenant))

                tenant.owner = successor
                self.assertEqual(search.can_manage(base, successor, tenant), scope == "tenant")
                self.assertEqual(search.can_manage(base, creator, tenant), scope != "tenant")

    def test_source_limit_counts_split_passages_and_preserves_citation_boundaries(self):
        full_passage = "é" * 850
        short_passages = ["Short passage."] * 62
        body = "\r\n\r\n".join([full_passage + "z", *short_passages])
        form = DocumentForm({"title": "Boundary", "body": body})
        self.assertTrue(form.is_valid(), form.errors)
        self.assertEqual(
            list(search.paragraphs(form.cleaned_data["body"])),
            [full_passage, "z", *short_passages],
        )

        overflow = DocumentForm({"title": "Boundary", "body": body + "\r\n\r\nExtra."})
        self.assertFalse(overflow.is_valid())
        self.assertIn("body", overflow.errors)

    def test_word_and_trigram_features_normalize_unicode_and_use_the_base_key(self):
        words, trigrams = search.features("ﬁltre MÉTHODE filtre", b"first")
        query = "me\u0301thode, filtre"
        self.assertEqual((words, trigrams), search.features(query, b"first"))
        self.assertEqual(len(words), 2)
        self.assertAlmostEqual(math.hypot(*trigrams["values"]), 1.0)

        other_words, other_trigrams = search.features(query, b"second")
        self.assertTrue(set(words).isdisjoint(other_words))
        self.assertNotEqual(trigrams["indices"], other_trigrams["indices"])

    @override_settings(WORKSPACE_EMBEDDING_URL="http://127.0.0.1:11434")
    def test_invalid_embedding_values_never_reach_vector_search(self):
        base = KnowledgeBase(search_key=b"base")
        with (
            patch.object(workspace_embeddings, "Client") as client,
            patch.object(search, "ranked_points") as rank,
        ):
            api = client.return_value.__enter__.return_value
            api.get.return_value.json.return_value = {
                "models": [{"name": workspace_embeddings.MODEL, "size": 20}]
            }
            embed = api.post
            for value in (True, "1", math.nan, math.inf):
                with self.subTest(value=value):
                    embed.return_value.json.return_value = {
                        "model": workspace_embeddings.MODEL,
                        "embeddings": [[value] + [1.0] * (workspace_embeddings.DIMENSIONS - 1)],
                    }
                    self.assertEqual(search.semantic_nearest(base, "calibration"), ([], False))
                    embed.assert_called_once()
                    embed.reset_mock()
            rank.assert_not_called()
