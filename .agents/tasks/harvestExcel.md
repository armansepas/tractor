# Harvest: Enrich Excel via Digikala APIs

## Goal
Read API URL from `Cat` / `Product` sheet (column A) in `yadak-shop-product-cat-attrib.xlsx`,
fetch JSON, extract and append data to related sheets using openpyxl directly.

## Source(s)
- Excel: `data/yadak-shop-product-cat-attrib.xlsx`
- API responses: `data/cat-api-example.json` (category API), `data/product-api-example.json` (product API)

### Category API structure (`data.widgets[0].data`)
- `category` → `{id, title_en, title_fa}` (no `code`; slug from `meta.share_url`)
- `meta.share_url` → URL like `https://www.digikala.com/search/category-engine-oil/`
- `filters` → dict; keys starting with `attribute_*` each have `{title, type, options:[{id, title_fa, title_en}]}`

### Product API structure (`data.product`)
- `id`, `title_fa`, `category.code`, `brand.code/title_fa`, `specifications[].attributes[]`
- `default_variant.price.rrp_price`, `review.description`, `images.main.url[0]`

## Excel Sheets & Mappings

### Category flow (`harvestCategory.py`)
Reads `Cat` sheet `api` column → fetches JSON → populates:

| Sheet | Columns to fill |
|---|---|
| `Cat` | `CatSlug` = `product.category.code` |
| `Attrib` | `AttribCode` (slugified attr title), `AttribTitle` (Persian), `DataType` (None — not in API) |
| `CatAttrib` | (none — leave untouched) |
| `CatAttribOption` | `AttribCode`, `CatSlug`, `AttribOption` (each value in `specifications[].attributes[].values[]`) |

### Product flow (`harvestProduct.py`)
Reads `Product` sheet `api` column → fetches JSON → populates:

| Sheet | Columns to fill |
|---|---|
| `Product` | `ProductCode` (`dkp-{id}`), `ProductTitle` (`title_fa`), `ProductDisplayTitle` (same), `ProductSKU` (same), `AttachmentId` (first image URL), `ProductRRP` (`default_variant.price.rrp_price`), `ProductDescription` (`review.description`), `BrandName` (`brand.title_fa`), `BrandCode` (`brand.code`), `CatSlug` (`category.code`) |
| `ProductAttribValue` | `ProductSKU` (`dkp-{id}`), `AttribCode` (slugified attr title), `Value` (first value string) |

## Relational model (SQL-like)
- `Attrib` is the master table (key: `AttribCode`)
- `CatAttribOption` references `AttribCode` + `CatSlug` (foreign key to `Cat`)
- `ProductAttribValue` references `ProductSKU` (foreign key to `Product`) + `AttribCode` (foreign key to `Attrib`)
- Dedup by checking existence of the key combination before inserting

## Core rules
- **openpyxl only** — no pandas for Excel I/O
- **Append-only** — never overwrite existing rows or formatting; skip rows that already have data
- **Save after each row** — write workbook after each processed record
- **Dedup** — skip Attrib / CatAttribOption / ProductAttribValue entries that already exist (by code combination)
- **Progress logs** — print search/API status + row addition at each step
- **Rate limiting** — polite delay between requests
- **2 flows, 1 helper**: `harvestCategory.py`, `harvestProduct.py`, `helpers.py`

## Output
Saves directly back to `data/yadak-shop-product-cat-attrib.xlsx`.

## Checklist
- [ ] `helpers.py` — HTTP fetch + slugify + workbook load/save helpers
- [ ] `harvestCategory.py` — Cat → Cat/Attrib/CatAttrib/CatAttribOption
- [ ] `harvestProduct.py` — Product → Product/ProductAttribValue
- [ ] Update `mainHarvest.py` to call both flows
- [ ] Respect `start.md` rules (camelCase, atomic writes, no full runs)
