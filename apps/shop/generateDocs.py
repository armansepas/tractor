import csv
import os
from collections import defaultdict

def generate_docs():
    script_dir = os.path.dirname(os.path.abspath(__file__))
    csv_path = os.path.join(script_dir, 'digikala-category-attribute.csv')
    output_path = os.path.join(script_dir, 'category-attributes.csv')

    catslug_attribs = defaultdict(set)
    with open(csv_path, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            catslug_attribs[row['CatSlug']].add(row['AttribTitle'])

    catslugs = sorted(catslug_attribs.keys())
    max_len = max(len(v) for v in catslug_attribs.values())

    with open(output_path, 'w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow(catslugs)
        for i in range(max_len):
            row_vals = []
            for cat in catslugs:
                attribs = sorted(catslug_attribs[cat])
                val = attribs[i] if i < len(attribs) else ''
                row_vals.append(val)
            writer.writerow(row_vals)

if __name__ == '__main__':
    generate_docs()
