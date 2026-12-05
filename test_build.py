"""Checks for catalogue input and generated search-engine output."""
import copy
import json
import re
import unittest
from unittest.mock import patch
from pathlib import Path

import build


class CatalogueBuildTests(unittest.TestCase):
    def setUp(self):
        self.config = json.loads((Path(__file__).parent / "site.config.json").read_text())

    def test_unique_catalogue_and_sitemap_scope(self):
        games = build.validate_config(self.config)
        urls = build.sitemap_urls(self.config, games)
        self.assertEqual(len(urls), len(set(urls)))
        # External game hosts stay out of the hub sitemap; only hub-host
        # launch URLs (game9k.netlify.app/play/...) are included.
        self.assertNotIn("https://donair.funapps.ca/", urls)
        self.assertNotIn("https://clams.funapps.ca/", urls)
        self.assertIn("https://game9k.netlify.app/packet-trace/", urls)
        self.assertIn("https://game9k.netlify.app/play/harbour-lights/", urls)
        self.assertTrue(all(url.startswith("https://game9k.netlify.app/") for url in urls))
        from urllib.parse import urlsplit
        host = urlsplit(self.config["base_url"]).hostname
        expected_play = sum(
            bool(game.get("include_play_url_in_sitemap"))
            and (urlsplit(game["url"]).hostname == host or (urlsplit(game["url"]).hostname or "").endswith("." + host))
            for game in games
        )
        self.assertEqual(len(games) + 3 + len(build.INFO_PAGES) + expected_play + len(build.lifestyle.routes(build.lifestyle.read("apps.json"))), len(urls))

    def test_verification_and_editorial_ads_are_enabled_separately(self):
        publisher = build.publisher
        options = {"ADSENSE_PUBLISHER_ID": "ca-pub-1111222233334444"}
        with patch.dict("os.environ", {}, clear=True):
            self.assertEqual(publisher.verification(publisher.settings()), "")
            self.assertEqual(publisher.article_placement(publisher.settings()), "")
        with patch.dict("os.environ", options, clear=True):
            self.assertIn("ca-pub-1111222233334444", publisher.verification(publisher.settings()))
            self.assertEqual(publisher.article_placement(publisher.settings()), "")
        with patch.dict("os.environ", {**options, "ADSENSE_ARTICLE_SLOT": "1234567890"}, clear=True):
            with self.assertRaises(ValueError):
                publisher.settings()
        options.update(ADSENSE_ARTICLE_SLOT="1234567890", ADSENSE_CMP="google-privacy-messaging")
        with patch.dict("os.environ", options, clear=True):
            self.assertIn('data-ad-slot="1234567890"', publisher.article_placement(publisher.settings()))
        with patch.dict("os.environ", {**options, "CONTEXT": "deploy-preview"}, clear=True):
            self.assertEqual(publisher.settings(), publisher.Adsense())
        for invalid in ["pub-0000000000000000", 'pub-1234"><script>', "ca-"]:
            with self.subTest(invalid=invalid), patch.dict("os.environ", {"ADSENSE_PUBLISHER_ID": invalid}, clear=True):
                with self.assertRaises(ValueError):
                    publisher.settings()

    def test_analytics_requires_an_explicit_public_site(self):
        with patch.dict("os.environ", {}, clear=True):
            self.assertEqual(build.analytics_tag(), "")
        options = {"UMAMI_SCRIPT_URL": "https://stats.example.com/script.js",
                   "UMAMI_WEBSITE_ID": "bf1a19b6-e3a8-44fa-9480-d2edb6355047"}
        with patch.dict("os.environ", options):
            self.assertIn('data-domains="game9k.netlify.app"', build.analytics_tag())
        with patch.dict("os.environ", {**options, "UMAMI_SCRIPT_URL": "javascript:alert(1)"}):
            with self.assertRaises(ValueError):
                build.analytics_tag()

    def test_every_lifestyle_app_and_regional_guide_has_a_sitemap_url(self):
        apps = build.lifestyle.read("apps.json")
        games = build.validate_config(self.config)
        urls = set(build.sitemap_urls(self.config, games))
        for path in build.lifestyle.routes(apps):
            self.assertIn(self.config["base_url"] + path, urls)
        labels = {g["slug"]: g["name"] for g in games}
        for app in apps:
            related = app["related_game"]
            self.assertEqual(labels[related["slug"]], related["name"])

    def test_duplicate_game_rejected(self):
        self.config["games"].append(copy.deepcopy(self.config["games"][0]))
        with self.assertRaisesRegex(ValueError, "Duplicate game slug"):
            build.validate_config(self.config)

    def test_duplicate_play_url_rejected(self):
        self.config["games"][1]["local_bundle"] = False
        self.config["games"][1]["url"] = self.config["games"][0]["url"]
        with self.assertRaisesRegex(ValueError, "Duplicate game URL"):
            build.validate_config(self.config)

    def test_unsafe_url_and_slug_rejected(self):
        for url in ("javascript:alert(1)", "https://user:password@example.com/", "http://example.com/"):
            with self.subTest(url=url), self.assertRaises(ValueError):
                build.validate_url(url, "game")
        self.config["games"][0]["slug"] = "../../outside"
        with self.assertRaisesRegex(ValueError, "Invalid game slug"):
            build.validate_config(self.config)

    def test_html_and_structured_data_escaped(self):
        game = copy.deepcopy(self.config["games"][0])
        game["name"] = 'Name <script>alert("x")</script>'
        game["description"] = '</script><img src=x onerror="alert(1)">'
        page = build.detail_page(self.config, game, [game])
        self.assertNotIn('<img src=x', page)
        self.assertIn('&lt;script&gt;', page)
        self.assertIn('\\u003c/script\\u003e', page)

    def test_draft_game_excluded(self):
        self.config["games"][0]["published"] = False
        games = build.validate_config(self.config)
        self.assertNotIn(self.config["games"][0]["slug"], [game["slug"] for game in games])

    def test_local_bundle_url_matches_its_published_route(self):
        game = self.config["games"][0]
        game["local_bundle"] = True
        game["url"] = "https://example.com/"
        with self.assertRaisesRegex(ValueError, "local bundle must use"):
            build.validate_config(self.config)
        game["url"] = f"https://game9k.netlify.app/play/{game['slug']}/"
        self.assertTrue(build.validate_config(self.config))


class LanguageToggleTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(__file__).parent
        self.i18n = (self.root / "i18n.js").read_text(encoding="utf-8")
        self.index = (self.root / "index.html").read_text(encoding="utf-8")

    def test_twelve_languages_with_vietnamese_default(self):
        codes = re.findall(r"\{ code: '(\w+)'", self.i18n)
        self.assertEqual(len(codes), 12)
        self.assertEqual(codes[0], "vi")
        self.assertIn("DEFAULT_LANG = 'vi'", self.i18n)
        self.assertIn("game9k-lang-v1", self.i18n)
        # Arabic is the only right-to-left language.
        self.assertEqual(self.i18n.count("dir: 'rtl'"), 1)
        self.assertIn("{ code: 'ar'", self.i18n)

    def test_every_language_has_identical_keys(self):
        langs = ["vi", "en", "fr", "es", "zh", "ja", "ko", "de", "pt", "ru", "ar", "hi"]
        blocks = {}
        for lang in langs:
            start = self.i18n.index(f"    {lang}: {{")
            rest = self.i18n[start:]
            end = len(rest)
            for other in langs:
                if other == lang:
                    continue
                idx = rest.find(f"\n    {other}: {{", 10)
                if 0 < idx < end:
                    end = idx
            close = rest.find("\n  };")
            if 0 < close < end:
                end = close
            blocks[lang] = set(re.findall(r"'([A-Za-z0-9.]+)':", rest[:end]))
        for lang in langs:
            self.assertEqual(blocks[lang], blocks["vi"], f"{lang} keys differ from vi")

    def test_homepage_defaults_to_vietnamese_with_toggle(self):
        self.assertIn('<html lang="vi">', self.index)
        self.assertIn('id="lang-toggle"', self.index)
        self.assertIn('id="lang-menu"', self.index)
        self.assertIn('src="i18n.js"', self.index)
        self.assertIn('href="i18n.css"', self.index)
        # Vietnamese default copy is server-rendered (no flash of English).
        self.assertIn("Bỏ qua tới trò chơi", self.index)
        self.assertIn("Bến cảng", self.index)
        # i18n.js loads before the dynamic renderers that consume Game9KI18n.
        self.assertLess(self.index.index('src="i18n.js"'), self.index.index('src="app.js"'))
        self.assertLess(self.index.index('src="i18n.js"'), self.index.index('src="catalogue.js"'))

    def test_every_homepage_key_exists_in_dictionary(self):
        used = set(re.findall(r'data-i18n(?:-html|-placeholder|-aria-label|-alt|-title|-content|-template|-aria-template)?="([^"]+)"', self.index))
        self.assertTrue(used)
        for key in used:
            self.assertIn(f"'{key}'", self.i18n, f"missing translation key {key}")

    def test_build_publishes_i18n_assets_and_detail_toggle(self):
        self.assertIn("i18n.js", build.PUBLIC_FILES)
        self.assertIn("i18n.css", build.PUBLIC_FILES)
        head = build.page_head("T | Game9K", "D", "https://game9k.netlify.app/x/")
        self.assertIn('<html lang="vi">', head)
        self.assertIn('id="lang-toggle"', head)
        self.assertIn("/i18n.js", head)
        self.assertIn("/i18n.css", head)


if __name__ == "__main__":
    unittest.main()
