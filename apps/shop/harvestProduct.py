"""Product flow: read API URL from Product sheet, fetch JSON, populate Product + ProductAttribValue."""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from helpers import (
    loadWorkBook,
    saveWorkBook,
    fetchJson,
    slugify,
    findColumnIndex,
    rowIsPopulated,
    appendRow,
    collectExisting,
    delayBetweenRequests,
)

EXCEL_PATH = "data/yadak-shop-product-cat-attrib.xlsx"


def _asDict(val) -> dict:
    """Return val as a dict: unwrap single-item lists, treat None/non-dict as empty."""
    if isinstance(val, list):
        val = val[0] if val else {}
    return val if isinstance(val, dict) else {}


def extractProductFields(product: dict) -> dict[str, str | int | None]:
    """Pull all target field values from the 'product' JSON object."""
    productId = product.get("id")
    dkpCode = f"dkp-{productId}" if productId else None

    images = _asDict(product.get("images"))
    mainImg = _asDict(images.get("main"))
    imgUrls = mainImg.get("url") or []
    firstImgUrl = imgUrls[0] if imgUrls else None

    defaultVariant = _asDict(product.get("default_variant"))
    price = _asDict(defaultVariant.get("price"))
    rrpPrice = price.get("rrp_price")

    review = _asDict(product.get("review"))
    description = review.get("description")

    brand = _asDict(product.get("brand"))
    brandName = brand.get("title_fa")
    brandCode = brand.get("code")

    category = _asDict(product.get("category"))
    catSlug = category.get("code")

    titleFa = product.get("title_fa")

    return {
        "ProductCode": dkpCode,
        "ProductTitle": titleFa,
        "ProductDisplayTitle": titleFa,
        "ProductSKU": dkpCode,
        "AttachmentId": firstImgUrl,
        "ProductRRP": rrpPrice,
        "ProductDescription": description,
        "BrandName": brandName,
        "BrandCode": brandCode,
        "CatSlug": catSlug,
    }


def processProductRow(
    wsProduct, wsAttribValue, rowIndex: int, apiUrl: str
) -> None:
    """Process a single Product-sheet row: fetch API, update Product + ProductAttribValue."""
    print(f"[Product row {rowIndex}] Fetching API: {apiUrl}")
    data = fetchJson(apiUrl)

    product = data.get("data", {}).get("product", {})
    fields = extractProductFields(product)

    # --- update Product sheet row ---
    colMap = {}
    for header, value in fields.items():
        colIdx = findColumnIndex(wsProduct, header if header != "CatSlug" else "CatSlug (digi category)")
        if colIdx:
            wsProduct.cell(row=rowIndex, column=colIdx, value=value)
            colMap[header] = colIdx

    sku = fields["ProductSKU"]
    if sku:
        print(f"[Product row {rowIndex}] ProductSKU = {sku}")
    else:
        print(f"[Product row {rowIndex}] No product ID — skipping.")
        return

    # --- dedup set for ProductAttribValue ---
    skuCol = findColumnIndex(wsAttribValue, "ProductSKU")
    attribCodeCol = findColumnIndex(wsAttribValue, "AttribCode")
    valueCol = findColumnIndex(wsAttribValue, "Value")
    existingValues = collectExisting(
        wsAttribValue, [skuCol, attribCodeCol, valueCol]
    )

    # --- also ensure Attrib master rows exist ---
    wsAttrib = None
    try:
        wb = wsProduct.parent
        wsAttrib = wb["Attrib"]
    except Exception:
        pass

    attribCodeMasterCol = attribTitleCol = None
    if wsAttrib is not None:
        attribCodeMasterCol = findColumnIndex(wsAttrib, "AttribCode")
        attribTitleCol = findColumnIndex(wsAttrib, "AttribTitle")
        existingAttribCodes = {
            r[0] for r in collectExisting(wsAttrib, [attribCodeMasterCol]) if r[0]
        }
    else:
        existingAttribCodes = set()

    # --- process specifications ---
    specifications = product.get("specifications", [])
    newAttribValues = 0
    newAttribs = 0

    for spec in specifications:
        for attr in spec.get("attributes", []):
            attrTitle = attr.get("title", "")
            attrCode = slugify(attrTitle)
            values = attr.get("values", [])

            # ensure Attrib master row exists
            if attrCode not in existingAttribCodes:
                if wsAttrib is not None:
                    appendRow(wsAttrib, {
                        attribCodeMasterCol: attrCode,
                        attribTitleCol: attrTitle,
                    })
                    existingAttribCodes.add(attrCode)
                    newAttribs += 1
                    print(f"  + Attrib: {attrCode} -> {attrTitle}")

            # add ProductAttribValue for each value
            for val in values:
                cleanVal = val.strip()
                if not cleanVal:
                    continue
                key = (sku, attrCode, cleanVal)
                if key not in existingValues:
                    appendRow(wsAttribValue, {
                        skuCol: sku,
                        attribCodeCol: attrCode,
                        valueCol: cleanVal,
                    })
                    existingValues.add(key)
                    newAttribValues += 1
                    print(f"  + ProductAttribValue: {sku} | {attrCode} | {cleanVal}")

    print(f"[Product row {rowIndex}] Added {newAttribs} attrib(s), {newAttribValues} value(s)")


def harvestProducts() -> None:
    """Iterate over Product sheet rows that have an API URL but no ProductCode yet."""
    wb = loadWorkBook(EXCEL_PATH)
    wsProduct = wb["Product"]
    wsAttribValue = wb["ProductAttribValue"]

    apiCol = findColumnIndex(wsProduct, "api")
    productCodeCol = findColumnIndex(wsProduct, "ProductCode")

    for rowIndex in range(2, wsProduct.max_row + 1):
        apiUrl = wsProduct.cell(row=rowIndex, column=apiCol).value
        if not apiUrl or not str(apiUrl).strip():
            print(f"[Product row {rowIndex}] No API URL — skipping.")
            continue

        if rowIsPopulated(wsProduct, rowIndex, productCodeCol):
            print(f"[Product row {rowIndex}] Already processed (ProductCode populated) — skipping.")
            continue

        try:
            processProductRow(wsProduct, wsAttribValue, rowIndex, apiUrl)
        except Exception as exc:
            print(f"[Product row {rowIndex}] ERROR: {exc}")

        saveWorkBook(wb, EXCEL_PATH)
        delayBetweenRequests()

    print("[harvestProduct] Done.")


if __name__ == "__main__":
    harvestProducts()
