# Brand Journal

Assign a customer-invoice journal and a vendor-bill journal to each brand, and
apply them automatically on the invoices created with that brand.

## Configuration

1. Go to *Settings > Users & Companies > Brands* (or *Contacts > Brands*) and
   open a brand.
2. Set **Customer Invoice Journal** (a sale journal) and **Vendor Bill
   Journal** (a purchase journal).

Both fields are restricted to journals of the right type and to the companies
currently allowed.

## Usage

- Creating a customer invoice, credit note or sales receipt with a brand
  replaces the journal of the invoice by the brand's *Customer Invoice
  Journal*.
- Creating a vendor bill, vendor credit note or purchase receipt with a brand
  replaces the journal by the brand's *Vendor Bill Journal*.
- On a draft invoice, changing the brand updates the journal accordingly.
- Other journal entries are never touched, and a brand without journals leaves
  the journal of the invoice as it is.

## Notes on the Odoo 18.0 migration

The behaviour is unchanged. `account.move.journal_id` is a stored computed
field in Odoo 18.0 as well, so the module keeps writing the brand journal in
`create()` and in the `brand_id` onchange, which takes precedence over the
computed default. Nothing that the module does is provided by core Odoo 18.0,
since brands are not a core concept.
