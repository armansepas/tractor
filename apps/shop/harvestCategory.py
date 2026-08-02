"""Category flow: read API URL from Cat sheet, fetch JSON, populate Cat / Attrib / CatAttribOption.

The category API response (data.widgets[0].data) contains:
  - category: {id, title_en, title_fa} (no code field)
  - meta.share_url: e.g. https://www.digikala.com/search/category-engine-oil/
  - filters: dict with keys like attribute_936, each {title, type, options:[{id,title_fa,title_en}]}
"""

import sys
import os
import re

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


def extractCatSlugFromUrl(url: str) -> str | None:
    """Parse 'https://www.digikala.com/search/category-engine-oil/' -> 'engine-oil'."""
    if not url:
        return None
    match = re.search(r"category-([a-z0-9-]+)/?", url)
    return match.group(1) if match else None


def extractCategoryData(data: dict) -> dict:
    """Pull category-level fields from the category API response.

    Returns a dict with keys: catSlug, attributes.
    attributes is a list of (title: str, options: list[str]) tuples.
    """
    widgetData = data.get("data", {}).get("widgets", [{}])[0].get("data", {})
    meta = widgetData.get("meta", {})
    shareUrl = meta.get("share_url", "")
    catSlug = extractCatSlugFromUrl(shareUrl)

    filters = widgetData.get("filters", {})
    attributes = []
    for key, filterData in filters.items():
        if not key.startswith("attribute_"):
            continue
        attrTitle = filterData.get("title", "")
        options = filterData.get("options") or filterData.get("top_options", [])
        optionValues = [opt.get("title_fa", opt.get("title_en", "")) for opt in options]
        optionValues = [v.strip() for v in optionValues if v and str(v).strip()]
        attributes.append((attrTitle, optionValues))

    return {
        "catSlug": catSlug,
        "attributes": attributes,
    }


def processCategoryRow(wsCat, wsAttrib, wsCatAttribOption, rowIndex: int, apiUrl: str) -> None:
    """Process a single Cat-sheet row: fetch API, update Cat + Attrib + CatAttribOption."""
    print(f"[Cat row {rowIndex}] Fetching API: {apiUrl}")
    data = fetchJson(apiUrl)

    catData = extractCategoryData(data)
    catSlug = catData["catSlug"]

    if not catSlug:
        print(f"[Cat row {rowIndex}] No category slug found — skipping.")
        return

    # --- update Cat sheet row (CatSlug only) ---
    catSlugCol = findColumnIndex(wsCat, "CatSlug (digi category)")
    wsCat.cell(row=rowIndex, column=catSlugCol, value=catSlug)
    print(f"[Cat row {rowIndex}] CatSlug = {catSlug}")

    # --- dedup sets ---
    attribCodeCol = findColumnIndex(wsAttrib, "AttribCode")
    attribTitleCol = findColumnIndex(wsAttrib, "AttribTitle")
    dataTypeCol = findColumnIndex(wsAttrib, "DataType")
    existingAttribCodes = {
        row[0] for row in collectExisting(wsAttrib, [attribCodeCol]) if row[0]
    }

    optionCodeCol = findColumnIndex(wsCatAttribOption, "AttribCode")
    optionCatSlugCol = findColumnIndex(wsCatAttribOption, "CatSlug (digi category)")
    optionTitleCol = findColumnIndex(wsCatAttribOption, "AttribTitle")
    optionValueCol = findColumnIndex(wsCatAttribOption, "AttribOption")
    existingOptions = collectExisting(
        wsCatAttribOption, [optionCodeCol, optionCatSlugCol, optionValueCol]
    )

    # --- process attributes from filters ---
    newAttribs = 0
    newOptions = 0

    for attrTitle, optionValues in catData["attributes"]:
        attrCode = slugify(attrTitle)

        # add new attrib (master table)
        if attrCode not in existingAttribCodes:
            appendRow(wsAttrib, {
                attribCodeCol: attrCode,
                attribTitleCol: attrTitle,
                dataTypeCol: None,
            })
            existingAttribCodes.add(attrCode)
            newAttribs += 1
            print(f"  + Attrib: {attrCode} -> {attrTitle}")

        # add new options for this (attrib, category)
        for optVal in optionValues:
            cleanVal = optVal.strip()
            if not cleanVal:
                continue
            key = (attrCode, catSlug, cleanVal)
            if key not in existingOptions:
                appendRow(wsCatAttribOption, {
                    optionCodeCol: attrCode,
                    optionCatSlugCol: catSlug,
                    optionTitleCol: attrTitle,
                    optionValueCol: cleanVal,
                })
                existingOptions.add(key)
                newOptions += 1
                print(f"  + CatAttribOption: {attrCode} | {catSlug} | {cleanVal}")

    print(f"[Cat row {rowIndex}] Added {newAttribs} attrib(s), {newOptions} option(s)")


def harvestCategories() -> None:
    """Iterate over Cat sheet rows that have an API URL but no CatSlug yet."""
    wb = loadWorkBook(EXCEL_PATH)
    wsCat = wb["Cat"]

    apiCol = findColumnIndex(wsCat, "api")
    catSlugCol = findColumnIndex(wsCat, "CatSlug (digi category)")
    wsAttrib = wb["Attrib"]
    wsCatAttribOption = wb["CatAttribOption"]

    # Build the set of catSlugs that already have options populated.
    # We only skip a row when BOTH the CatSlug is set AND options already exist,
    # so that rows whose CatSlug was written but options were never populated
    # are still processed.
    optionCatSlugCol = findColumnIndex(wsCatAttribOption, "CatSlug (digi category)")
    processedCatSlugs: set[str] = {
        row[0]
        for row in collectExisting(wsCatAttribOption, [optionCatSlugCol])
        if row[0]
    }

    for rowIndex in range(2, wsCat.max_row + 1):
        apiUrl = wsCat.cell(row=rowIndex, column=apiCol).value
        if not apiUrl or not str(apiUrl).strip():
            print(f"[Cat row {rowIndex}] No API URL — skipping.")
            continue

        existingSlug = wsCat.cell(row=rowIndex, column=catSlugCol).value
        if existingSlug and str(existingSlug).strip() in processedCatSlugs:
            print(f"[Cat row {rowIndex}] Already fully processed (CatSlug + options exist) — skipping.")
            continue

        try:
            processCategoryRow(wsCat, wsAttrib, wsCatAttribOption, rowIndex, apiUrl)
        except Exception as exc:
            print(f"[Cat row {rowIndex}] ERROR: {exc}")

        saveWorkBook(wb, EXCEL_PATH)
        delayBetweenRequests()

    print("[harvestCategory] Done.")


if __name__ == "__main__":
    harvestCategories()
