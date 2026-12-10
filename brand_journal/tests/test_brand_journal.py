# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).

from lxml import etree

from odoo.tests import TransactionCase


class TestBrandJournal(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.env = cls.env(context=dict(cls.env.context, tracking_disable=True))
        cls.company = cls.env.company
        cls.partner = cls.env["res.partner"].create({"name": "Brand Journal Partner"})
        cls.sale_journal = cls.env["account.journal"].create(
            {
                "name": "Brand Sales Journal",
                "code": "BJS1",
                "type": "sale",
                "company_id": cls.company.id,
            }
        )
        cls.other_sale_journal = cls.env["account.journal"].create(
            {
                "name": "Other Sales Journal",
                "code": "BJS2",
                "type": "sale",
                "company_id": cls.company.id,
            }
        )
        cls.purchase_journal = cls.env["account.journal"].create(
            {
                "name": "Brand Purchase Journal",
                "code": "BJP1",
                "type": "purchase",
                "company_id": cls.company.id,
            }
        )
        cls.general_journal = cls.env["account.journal"].create(
            {
                "name": "Brand General Journal",
                "code": "BJG1",
                "type": "general",
                "company_id": cls.company.id,
            }
        )
        cls.brand = cls.env["res.brand"].create(
            {
                "name": "Brand With Journals",
                "journal_id": cls.sale_journal.id,
                "purchase_journal_id": cls.purchase_journal.id,
            }
        )
        cls.brand_without_journals = cls.env["res.brand"].create(
            {"name": "Brand Without Journals"}
        )

    def _create_move(self, vals=None):
        values = {
            "move_type": "out_invoice",
            "partner_id": self.partner.id,
        }
        values.update(vals or {})
        return self.env["account.move"].create(values)

    def test_brand_journals_are_stored_on_brand(self):
        self.assertEqual(self.brand.journal_id, self.sale_journal)
        self.assertEqual(self.brand.purchase_journal_id, self.purchase_journal)

    def test_brand_journals_are_in_brand_form_view(self):
        view = self.env["res.brand"].get_view(
            view_id=self.env.ref("brand.res_brand_form_view").id,
            view_type="form",
        )
        arch = etree.XML(view["arch"])
        self.assertTrue(arch.xpath("//field[@name='journal_id']"))
        self.assertTrue(arch.xpath("//field[@name='purchase_journal_id']"))

    def test_brand_journal_from_brand(self):
        move_model = self.env["account.move"]
        self.assertFalse(move_model._brand_journal_from_brand(self.brand, "entry"))
        self.assertEqual(
            move_model._brand_journal_from_brand(self.brand, "out_invoice"),
            self.sale_journal,
        )
        self.assertEqual(
            move_model._brand_journal_from_brand(self.brand, "out_refund"),
            self.sale_journal,
        )
        self.assertEqual(
            move_model._brand_journal_from_brand(self.brand, "in_invoice"),
            self.purchase_journal,
        )
        self.assertEqual(
            move_model._brand_journal_from_brand(self.brand, "in_refund"),
            self.purchase_journal,
        )

    def test_create_customer_invoice_uses_brand_journal(self):
        move = self._create_move({"brand_id": self.brand.id})
        self.assertEqual(move.journal_id, self.sale_journal)

    def test_create_customer_invoice_overrides_given_journal(self):
        move = self._create_move(
            {
                "brand_id": self.brand.id,
                "journal_id": self.other_sale_journal.id,
            }
        )
        self.assertEqual(move.journal_id, self.sale_journal)

    def test_create_vendor_bill_uses_brand_purchase_journal(self):
        move = self._create_move(
            {
                "move_type": "in_invoice",
                "brand_id": self.brand.id,
                "journal_id": self.sale_journal.id,
            }
        )
        self.assertEqual(move.journal_id, self.purchase_journal)

    def test_create_without_brand_keeps_given_journal(self):
        move = self._create_move({"journal_id": self.sale_journal.id})
        self.assertEqual(move.journal_id, self.sale_journal)

    def test_create_with_brand_without_journal_keeps_given_journal(self):
        move = self._create_move(
            {
                "brand_id": self.brand_without_journals.id,
                "journal_id": self.other_sale_journal.id,
            }
        )
        self.assertEqual(move.journal_id, self.other_sale_journal)

    def test_create_journal_entry_keeps_given_journal(self):
        move = self._create_move(
            {
                "move_type": "entry",
                "brand_id": self.brand.id,
                "journal_id": self.general_journal.id,
            }
        )
        self.assertEqual(move.journal_id, self.general_journal)

    def test_write_brand_updates_draft_invoice_journal(self):
        move = self._create_move({"journal_id": self.other_sale_journal.id})
        self.assertEqual(move.journal_id, self.other_sale_journal)
        move.write({"brand_id": self.brand.id})
        self.assertEqual(move.journal_id, self.sale_journal)

    def test_write_brand_on_cancelled_invoice_keeps_journal(self):
        move = self._create_move({"journal_id": self.other_sale_journal.id})
        move.button_cancel()
        move.write({"brand_id": self.brand.id})
        self.assertEqual(move.journal_id, self.other_sale_journal)

    def test_write_other_field_keeps_journal(self):
        move = self._create_move({"brand_id": self.brand.id})
        move.write({"ref": "not a brand change"})
        self.assertEqual(move.journal_id, self.sale_journal)

    def test_onchange_brand_applies_brand_journal(self):
        move = self.env["account.move"].new(
            {
                "move_type": "out_invoice",
                "partner_id": self.partner.id,
                "journal_id": self.other_sale_journal.id,
            }
        )
        self.assertEqual(move.journal_id, self.other_sale_journal)
        move.brand_id = self.brand
        move._onchange_brand_id()
        self.assertEqual(move.journal_id, self.sale_journal)

    def test_onchange_clearing_brand_restores_default_journal(self):
        move = (
            self.env["account.move"]
            .with_context(default_journal_id=self.other_sale_journal.id)
            .new(
                {
                    "move_type": "out_invoice",
                    "partner_id": self.partner.id,
                    "journal_id": self.other_sale_journal.id,
                    "brand_id": self.brand.id,
                }
            )
        )
        move._onchange_brand_id()
        self.assertEqual(move.journal_id, self.sale_journal)
        move.brand_id = False
        move._onchange_brand_id()
        self.assertEqual(move.journal_id, self.other_sale_journal)
