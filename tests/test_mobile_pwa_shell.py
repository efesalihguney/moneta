import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import app  # noqa: E402


class TestMobilePwaShell(unittest.TestCase):
    """Faz 1: Mobil Uygulama Kabuğu, PWA Altyapısı ve Alt Gezinme Çubuğu (Bottom Nav) Testleri."""

    def setUp(self):
        app.config['TESTING'] = True
        app.config['CSRF_ENABLED_IN_TESTS'] = False
        self.client = app.test_client()

    def test_manifest_json_returns_200_and_valid_pwa_fields(self):
        """/manifest.json 200 OK, doğru MIME türü, display: standalone ve geçerli ikonlar içermeli."""
        res = self.client.get('/manifest.json')
        self.assertEqual(res.status_code, 200)
        self.assertIn('application/manifest+json', res.content_type)

        data = res.get_json()
        self.assertIsInstance(data, dict)
        self.assertEqual(data.get('name'), 'Moneta')
        self.assertEqual(data.get('short_name'), 'Moneta')
        self.assertEqual(data.get('display'), 'standalone')
        self.assertEqual(data.get('start_url'), '/')
        self.assertTrue(data.get('theme_color'))
        self.assertTrue(data.get('background_color'))

        icons = data.get('icons')
        self.assertIsInstance(icons, list)
        self.assertGreaterEqual(len(icons), 2)
        for icon in icons:
            icon_res = self.client.get(icon['src'])
            self.assertEqual(icon_res.status_code, 200, f"İkon erişilemedi: {icon['src']}")

    def test_service_worker_returns_200_and_uses_network_first_for_live_data(self):
        """/sw.js 200 OK, application/javascript MIME türü ve network-first stratejisiyle sunulmalı."""
        res = self.client.get('/sw.js')
        self.assertEqual(res.status_code, 200)
        self.assertIn('javascript', res.content_type)
        self.assertEqual(res.headers.get('Service-Worker-Allowed'), '/')

        sw_body = res.get_data(as_text=True)
        self.assertIn("CACHE_NAME", sw_body)
        self.assertIn("url.pathname.startsWith('/api/')", sw_body)
        self.assertIn("req.mode === 'navigate'", sw_body)
        self.assertIn("fetch(req).catch", sw_body)

    def test_authenticated_dashboard_renders_pwa_meta_and_bottom_nav(self):
        """Giriş yapılmış oturumda /dashboard viewport-fit=cover, manifest ve bottom-nav içermeli."""
        with self.client.session_transaction() as sess:
            sess['user_id'] = 1
            sess['username'] = 'efoss13'
            sess['first_name'] = 'Efe'

        res = self.client.get('/dashboard?tab=portfolio')
        self.assertEqual(res.status_code, 200)
        html = res.get_data(as_text=True)

        self.assertIn('viewport-fit=cover', html)
        self.assertIn('name="apple-mobile-web-app-capable" content="yes"', html)
        self.assertIn('name="apple-mobile-web-app-status-bar-style" content="black-translucent"', html)
        self.assertIn('name="apple-mobile-web-app-title" content="Moneta"', html)
        self.assertIn('href="/manifest.json"', html)

        self.assertIn('id="mobileBottomNav"', html)
        self.assertIn('bottom-nav', html)
        self.assertIn('has-mobile-bottom-nav', html)
        self.assertIn('id="mobilePrivacyToggleBtn"', html)

        # Portföy sekmesi aktif vurgulanmalı
        self.assertRegex(
            html,
            r'class="mobile-bottom-nav-item\s+active"[^>]*data-mobile-tab="portfolio"',
        )

    def test_auth_pages_hide_bottom_navigation(self):
        """/login ve /register sayfalarında alt navigasyon (bottom-nav) gizlenmeli."""
        for auth_route in ('/login', '/register'):
            res = self.client.get(auth_route)
            self.assertEqual(res.status_code, 200)
            html = res.get_data(as_text=True)
            self.assertIn('viewport-fit=cover', html)
            self.assertIn('href="/manifest.json"', html)
            self.assertNotIn('id="mobileBottomNav"', html)
            self.assertNotIn('has-mobile-bottom-nav', html)

    def test_mobile_css_overflow_and_touch_target_standards(self):
        """fintech-theme.css yatay taşma korumasını, 44x44px dokunma alanını ve safe-area boşluğunu içermeli."""
        css_path = os.path.join(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
            'static',
            'css',
            'fintech-theme.css',
        )
        with open(css_path, 'r', encoding='utf-8') as f:
            css = f.read()

        self.assertIn('overflow-x: hidden;', css)
        self.assertIn('-webkit-tap-highlight-color: transparent;', css)
        self.assertIn('min-height: 44px;', css)
        self.assertIn('min-width: 44px;', css)
        self.assertIn('backdrop-filter: blur(12px);', css)
        self.assertIn('calc(80px + env(safe-area-inset-bottom))', css)


if __name__ == '__main__':
    unittest.main()
