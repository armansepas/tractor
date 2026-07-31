# === THIS FILE IS THE MAIN FILE FOR THE HARVEST SCRIPT ===
# === IT WOULD GET AN EXCEL FILE AND ADD DATA FROM THE HARVEST ===

import os
import sys

current_dir = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, current_dir)

from harvestCategory import harvestCategories
from harvestProduct import harvestProducts


# 1- get / update categories
#    Reads API URLs from Cat sheet, fetches JSON, populates CatSlug + Attrib + CatAttribOption


# 2- update atrributes
#    Handled within harvestCategories via specifications extraction


# 3- attribute options per category
#    Handled within harvestCategories via specifications extraction


# 4- update products
#    Reads API URLs from Product sheet, fetches JSON, populates Product columns


# 5- update attributes value per product
#    Handled within harvestProducts via specifications extraction


def main() -> None:
    """Run both flows sequentially: categories first, then products."""
    print("=== Harvest: Categories ===")
    harvestCategories()

    print("\n=== Harvest: Products ===")
    harvestProducts()

    print("\n=== Harvest complete ===")


if __name__ == "__main__":
    main()
