import os
import re
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import app  # noqa: E402


class TestMobileCardsAndCharts(unittest.TestCase):
    """Faz 2: Mobil 2 Sütunlu KPI Izgarası, Tablo-Kart Dönüşümü ve Grafik Optimizasyonu Testleri."""

    def setUp(self):
        app.config['TESTING'] = True
        app.config['CSRF_ENABLED_IN_TESTS'] = False
        self.client = app.test_client()
        self.css_path = os.path.join(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
            'static',
            'css',
            'fintech-theme.css',
        )
        with open(self.css_path, 'r', encoding='utf-8') as f:
            self.css_text = f.read()

    def test_authenticated_dashboard_and_tabs_render_200_with_mobile_hooks(self):
        """Giriş yapılmış oturumda ana panel ve tüm sekme görünümleri 200 OK dönmeli ve mobil sınıfları içermeli."""
        with self.client.session_transaction() as sess:
            sess['user_id'] = 1
            sess['username'] = 'efoss13'
            sess['first_name'] = 'Efe'

        for url in (
            '/dashboard',
            '/dashboard?tab=portfolio',
            '/dashboard?tab=transactions',
            '/dashboard?tab=goals',
        ):
            res = self.client.get(url)
            self.assertEqual(res.status_code, 200, f"Sayfa 200 OK dönmedi: {url}")

        html = self.client.get('/dashboard').get_data(as_text=True)
        self.assertIn('mobile-kpi-grid', html)
        self.assertIn('mobile-portfolio-kpi-row', html)
        self.assertIn('mobile-card-table', html)
        self.assertIn('mobile-chart-box', html)
        self.assertIn('getMobileBottomLegend()', html)
        self.assertIn("position: 'bottom'", html)

    def test_mobile_kpi_two_column_grid_css_rules(self):
        """@media (max-width: 767px) bloğu 2 sütunlu KPI ızgarası, tabular-nums, clamp() ve 12px dolgu içermeli."""
        self.assertIn('@media (max-width: 767px)', self.css_text)
        self.assertIn('grid-template-columns: repeat(2, minmax(0, 1fr))', self.css_text)
        self.assertIn('gap: 10px', self.css_text)
        self.assertIn('padding: 12px', self.css_text)
        self.assertIn('font-variant-numeric: tabular-nums', self.css_text)
        self.assertIn('clamp(', self.css_text)

    def test_mobile_table_to_card_transformation_css_and_filter_safety(self):
        """Geniş tablolar mobilde yatay kaydırmasız kartlara dönüşmeli ve JS canlı arama gizlemesini bozmamalı."""
        self.assertIn('.mobile-card-table-wrap', self.css_text)
        self.assertIn('overflow-x: visible', self.css_text)
        self.assertRegex(self.css_text, r'\.mobile-card-table\s+thead\s*\{\s*display:\s*none;')
        self.assertIn('#txTable tbody tr.tx-row', self.css_text)
        self.assertIn('#assetTable tbody tr.asset-row', self.css_text)
        self.assertIn('#recurringTable tbody tr.recurring-row', self.css_text)
        self.assertIn('#categoryManageTable tbody tr.cat-manage-row', self.css_text)

        # Canlı arama (row.style.display = 'none') çalışabilmesi için tr üzerinde display !important olmamalı
        tr_block = re.search(r'\.mobile-card-table\s+tbody\s+tr\s*\{([^}]+)\}', self.css_text)
        self.assertIsNotNone(tr_block)
        self.assertIn('display: grid;', tr_block.group(1))
        self.assertNotIn('display: grid !important', tr_block.group(1))

    def test_mobile_chart_container_height_and_width_constraints(self):
        """Grafik kapsayıcıları mobilde 100% genişlik, taşma engeli ve 220px-260px ideal yüksekliğe sahip olmalı."""
        chart_block = re.search(r'\.mobile-chart-box\s*\{([^}]+)\}', self.css_text)
        self.assertIsNotNone(chart_block)
        body = chart_block.group(1)
        self.assertIn('width: 100% !important', body)
        self.assertIn('max-width: 100%', body)
        self.assertIn('overflow: hidden', body)

        height_match = re.search(r'height:\s*(\d+)px', body)
        self.assertIsNotNone(height_match)
        height_px = int(height_match.group(1))
        self.assertGreaterEqual(height_px, 220)
        self.assertLessEqual(height_px, 260)


if __name__ == '__main__':
    unittest.main()
