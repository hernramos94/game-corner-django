import re
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.test import TestCase
from django.urls import reverse

from .models import Game, Platform


class GameTests(TestCase):
    def setUp(self):
        self.switch = Platform.objects.create(name="Nintendo Switch")
        self.xbox = Platform.objects.create(name="Xbox Series X")
        self.star = Game.objects.create(
            title="Star Voyager",
            platform=self.switch,
            price=Decimal("40"),
            original_price=Decimal("50"),
        )
        self.dungeon = Game.objects.create(
            title="Dungeon Quest",
            platform=self.xbox,
            price=Decimal("30"),
            condition="used",
        )

    def test_discount_percent(self):
        self.assertEqual(self.star.discount_percent, 20)
        self.assertEqual(self.dungeon.discount_percent, 0)

    def test_search(self):
        r = self.client.get(reverse("store:index"), {"q": "star"})
        self.assertEqual([g.title for g in r.context["games"]], ["Star Voyager"])

    def test_platform_filter(self):
        r = self.client.get(reverse("store:index"), {"platform": "Xbox"})
        self.assertEqual([g.title for g in r.context["games"]], ["Dungeon Quest"])

    def test_condition_filter(self):
        r = self.client.get(reverse("store:index"), {"condition": "used"})
        self.assertEqual([g.title for g in r.context["games"]], ["Dungeon Quest"])

    def test_detail_page(self):
        r = self.client.get(reverse("store:detail", args=[self.star.id]))
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.context["game"], self.star)

    def test_detail_page_not_found(self):
        r = self.client.get(reverse("store:detail", args=[9999]))
        self.assertEqual(r.status_code, 404)

    def test_original_price_cannot_be_lower_than_price(self):
        game = Game(
            title="Bad Price",
            platform=self.switch,
            price=Decimal("40"),
            original_price=Decimal("30"),
        )
        with self.assertRaises(ValidationError):
            game.clean()

    def test_condition_links_keep_filters(self):
        r = self.client.get(
            reverse("store:index"), {"q": "a&b", "platform": "Xbox"}
        )
        self.assertEqual(r.context["base_params"], "q=a%26b&platform=Xbox")
        self.assertContains(r, "q=a%26b&amp;platform=Xbox&amp;condition=new")

class PlatformTests(TestCase):
    def test_str_and_ordering(self):
        Platform.objects.create(name="Xbox")
        Platform.objects.create(name="PC")
        self.assertEqual([str(p) for p in Platform.objects.all()], ["PC", "Xbox"])

    def test_platform_with_games_is_protected(self):
        from django.db.models import ProtectedError

        pc = Platform.objects.create(name="PC")
        Game.objects.create(title="G", platform=pc, price=Decimal("1"))
        with self.assertRaises(ProtectedError):
            pc.delete()


class SeedDemoTests(TestCase):
    def test_seed_is_idempotent(self):
        import shutil
        import tempfile

        from django.core.management import call_command
        from django.test import override_settings

        tmp = tempfile.mkdtemp()
        try:
            with override_settings(MEDIA_ROOT=tmp):
                call_command("seed_demo", verbosity=0)
                count = Game.objects.count()
                call_command("seed_demo", verbosity=0)
                self.assertGreater(count, 0)
                self.assertEqual(Game.objects.count(), count)
                self.assertFalse(Game.objects.filter(image="").exists())
        finally:
            shutil.rmtree(tmp, ignore_errors=True)


class PaginationTests(TestCase):
    def setUp(self):
        pc = Platform.objects.create(name="PC")
        for i in range(30):
            Game.objects.create(
                title=f"Game {i:02d}", platform=pc, price=Decimal("5"), condition="used"
            )

    def test_first_page_has_12_games(self):
        r = self.client.get(reverse("store:index"))
        self.assertEqual(len(r.context["games"]), 12)
        self.assertEqual(r.context["total"], 30)

    def test_last_page_and_invalid_page(self):
        r = self.client.get(reverse("store:index"), {"page": 3})
        self.assertEqual(len(r.context["games"]), 6)
        r = self.client.get(reverse("store:index"), {"page": "abc"})
        self.assertEqual(r.context["page_obj"].number, 1)

    def test_page_links_keep_filters(self):
        r = self.client.get(
            reverse("store:index"), {"platform": "PC", "condition": "used"}
        )
        self.assertContains(r, "platform=PC&amp;condition=used&amp;page=2")


class SecurityTests(TestCase):
    def test_custom_404_page(self):
        r = self.client.get("/store/does-not-exist/")
        self.assertContains(r, "Page not found", status_code=404)

    def test_admin_login_is_locked_after_repeated_failures(self):
        from django.contrib.auth import get_user_model

        get_user_model().objects.create_superuser("boss", password="a-strong-pass-123")
        url = reverse("admin:login")
        for _ in range(5):
            self.client.post(url, {"username": "boss", "password": "wrong"})
        r = self.client.post(url, {"username": "boss", "password": "a-strong-pass-123"})
        self.assertEqual(r.status_code, 429)


class CybersecurityTests(TestCase):
    """Basic attack-surface checks against the app's own routes."""

    def setUp(self):
        self.pc = Platform.objects.create(name="PC")
        self.game = Game.objects.create(
            title="Safe Game", platform=self.pc, price=Decimal("10"),
            description="<script>alert(1)</script>",
        )

    def test_csp_header_blocks_inline_scripts(self):
        r = self.client.get(reverse("store:index"))
        csp = r["Content-Security-Policy"]
        self.assertIn("script-src 'self'", csp)
        self.assertNotIn("unsafe-inline", csp.split("style-src")[0])
        self.assertIn("frame-ancestors 'none'", csp)

    def test_pages_have_no_inline_script(self):
        for url in (reverse("store:index"), reverse("store:detail", args=[self.game.id])):
            html = self.client.get(url).content.decode()
            for tag in re.findall(r"<script[^>]*>", html):
                self.assertIn("src=", tag)

    def test_security_headers(self):
        r = self.client.get(reverse("store:index"))
        self.assertEqual(r["X-Content-Type-Options"], "nosniff")
        self.assertEqual(r["X-Frame-Options"], "DENY")

    def test_xss_in_search_is_escaped(self):
        payload = '"><script>alert(1)</script>'
        r = self.client.get(reverse("store:index"), {"q": payload, "platform": payload})
        self.assertNotContains(r, payload)
        self.assertNotContains(r, "<script>alert(1)</script>")

    def test_xss_in_description_is_escaped(self):
        r = self.client.get(reverse("store:detail", args=[self.game.id]))
        self.assertNotContains(r, "<script>alert(1)</script>")
        self.assertContains(r, "&lt;script&gt;")

    def test_sql_injection_payloads_do_not_leak_or_crash(self):
        for payload in ("' OR '1'='1", "'; DROP TABLE store_game;--", "1 UNION SELECT 1"):
            for param in ("q", "platform", "condition", "page"):
                r = self.client.get(reverse("store:index"), {param: payload})
                self.assertEqual(r.status_code, 200)
        self.assertEqual(Game.objects.count(), 1)

    def test_path_traversal_and_bad_ids(self):
        for path in ("/store/../admin/", "/store/%2e%2e/", "/store/-1/", "/store/1e3/"):
            self.assertIn(self.client.get(path).status_code, (301, 302, 404))

    def test_admin_requires_login(self):
        for url in ("/admin/", "/admin/store/game/", "/admin/store/platform/add/"):
            r = self.client.get(url)
            self.assertEqual(r.status_code, 302)
            self.assertIn("/admin/login/", r["Location"])

    def test_write_methods_are_not_accepted_on_public_pages(self):
        url = reverse("store:index")
        for method in ("post", "put", "patch", "delete", "trace"):
            self.assertEqual(getattr(self.client, method)(url).status_code, 405)
        self.assertEqual(self.client.head(url).status_code, 200)
        self.assertEqual(Game.objects.count(), 1)

    def test_404_does_not_leak_debug_info(self):
        r = self.client.get("/store/9999/")
        self.assertNotContains(r, "Traceback", status_code=404)
        self.assertNotContains(r, "SECRET_KEY", status_code=404)

    def test_admin_csrf_is_enforced(self):
        from django.test import Client
        from django.contrib.auth import get_user_model

        get_user_model().objects.create_superuser("root", password="a-strong-pass-123")
        c = Client(enforce_csrf_checks=True)
        r = c.post(reverse("admin:login"), {"username": "root", "password": "a-strong-pass-123"})
        self.assertEqual(r.status_code, 403)

    def test_secret_files_are_not_served(self):
        for path in ("/.env", "/db.sqlite3", "/static/../config/settings.py", "/media/../db.sqlite3"):
            self.assertEqual(self.client.get(path).status_code, 404)


class FaviconTests(TestCase):
    def test_favicon_does_not_404(self):
        r = self.client.get("/favicon.ico")
        self.assertEqual(r.status_code, 302)
        self.assertTrue(r["Location"].endswith("store/favicon.ico"))

    def test_pages_link_the_favicon(self):
        r = self.client.get(reverse("store:index"))
        self.assertContains(r, 'rel="icon"')
