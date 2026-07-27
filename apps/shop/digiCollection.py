import pandas as pd 

import requests as req

excel_file = './digikala-output.xlsx'

# DIGI URLS
digi_base_catogory_url = 'https://api.digikala.com/discovery/api/v2/categories'

tire_catagory_url = digi_base_catogory_url + '/8588/products?_rch=db340a7f7c4f&columns_per_page=3&page=1'
battery_catagory_url = digi_base_catogory_url + '/8194/products?_rch=db340a7f7c4f&columns_per_page=2&page=1'
motor_oil_catagory_url = digi_base_catogory_url + '/8164/products?_rch=db340a7f7c4f&columns_per_page=2&page=11'


def get_data_per_product(url):
    '''
      Get data from url - this is a function to get data from digikala api -
      it would parse the data recieved from the api and return it as a dataframe 
      where it says pass it means we would not change or add that column in the dataframe , default value is null . 
      with atleast the following columns: 
      
        - ProductDisplayTitle
    	- ProductSKU	: dkp-{NUMBER}
        - AttachmentId	: dkp-{NUMBER}.png
        - ProductRRP : rrp_price in data 
        - ProductPrice : pass
        - ProductDiscount : pass 
        - ProductDescription : string description
        - VendorId : pass
        - IsStar : pass
        - BrandCode : brand code in data
        - Category : the highest category that is not null in data . meaning category5 which is not null and is the there is no cat 6 . if cat 5 is not we use 4 that is also not null . starting the furthest in the cat array in data .                                                                     	
        - Quantity : pass 
        - ProductType : product as literal value


    '''
    response = req.get(url)
    data = response.json()

    widget_data = data.get('data', {}).get('widgets', [])
    products = []
    for w in widget_data:
        inner_widgets = w.get('data', {}).get('widgets', [])
        for iw in inner_widgets:
            wd = iw.get('data', {})
            if wd.get('product_type') != 'product':
                continue

        dl = wd.get('data_layer', {})
        category = dl.get('item_category5') or dl.get('item_category4') or dl.get('item_category3') or dl.get('item_category2', '')

        product_id = wd.get('id')
        sku = f"dkp-{product_id}" if product_id else None
        attachment_id = f"dkp-{product_id}.png" if product_id else None

        default_variant = wd.get('default_variant', {})
        price_data = default_variant.get('price', {})
        rrp_price = price_data.get('rrp_price')

        images = wd.get('images', {})
        main_image = images.get('main', {})
        image_urls = main_image.get('url', [])
        attachment_id = image_urls[0] if image_urls else attachment_id

        products.append({
            'ProductDisplayTitle': wd.get('title_fa') or wd.get('title_en', ''),
            'ProductSKU': sku,
            'AttachmentId': attachment_id,
            'ProductRRP': rrp_price,
            'ProductPrice': None,
            'ProductDiscount': None,
            'ProductDescription': wd.get('description', ''),
            'VendorId': None,
            'IsStar': None,
            'BrandCode': dl.get('brand', ''),
            'Category': category,
            'Quantity': None,
            'ProductType': 'product',
        })

    df = pd.DataFrame(products)
    return df


def get_category_attributes(url):
    '''
      this function would get the all the categorie wide attributes from the api
      and return it as a dataframe
    '''
    response = req.get(url)
    data = response.json()

    widget_data = data.get('data', {}).get('widgets', [{}])[0].get('data', {})
    category = widget_data.get('category', {})
    cat_slug = (category.get('title_en') or category.get('title_fa', '')).lower().replace(' ', '-')

    filters = widget_data.get('filters', {})

    rows = []
    for attrib_key, attrib_data in filters.items():
        attrib_title = attrib_data.get('title', '')
        attrib_type = attrib_data.get('type', '')

        options_raw = attrib_data.get('options', [])
        top_options = attrib_data.get('top_options', [])
        top_options_ids = {opt.get('id') for opt in top_options}

        if isinstance(options_raw, dict):
            continue

        for opt in options_raw:
            opt_id = opt.get('id')
            title_fa = opt.get('title_fa') or opt.get('title', '')
            title_en = opt.get('title_en') or opt.get('title', '')

            if 'options' in opt and isinstance(opt['options'], dict):
                nested = opt['options']
                opt_id = nested.get('id', opt_id)
                title_fa = nested.get('title_fa') or nested.get('title', title_fa)
                title_en = nested.get('title_en') or nested.get('title', title_en)

            rows.append({
                'CatAttribId': f"{attrib_key}_{opt_id}",
                'CatSlug': cat_slug,
                'AttribId': attrib_key,
                'AttribTitle': attrib_title,
                'AttribType': attrib_type,
                'OptionId': opt_id,
                'OptionTitleFa': title_fa,
                'OptionTitleEn': title_en,
                'IsTopOption': opt_id in top_options_ids,
            })

    df = pd.DataFrame(rows)
    return df


def append_to_excel(products_df, attributes_df, excel_path):
    '''
      Appends products and attributes to an excel file with 2 sheets.
      If the file does not exist it creates it.
      If the file exists it appends only new rows based on ProductSKU / CatAttribId.
    '''
    import os

    if os.path.exists(excel_path):
        try:
            existing_products = pd.read_excel(excel_path, sheet_name='products')
        except ValueError:
            existing_products = pd.DataFrame(columns=products_df.columns)
        try:
            existing_attributes = pd.read_excel(excel_path, sheet_name='attributes')
        except ValueError:
            existing_attributes = pd.DataFrame(columns=attributes_df.columns)
    else:
        existing_products = pd.DataFrame(columns=products_df.columns)
        existing_attributes = pd.DataFrame(columns=attributes_df.columns)

    if not existing_products.empty and 'ProductSKU' in existing_products.columns:
        new_products = products_df[~products_df['ProductSKU'].isin(existing_products['ProductSKU'])]
    else:
        new_products = products_df

    combined_products = pd.concat([existing_products, new_products], ignore_index=True)

    if not existing_attributes.empty and 'CatAttribId' in existing_attributes.columns and 'CatAttribId' in attributes_df.columns:
        new_attributes = attributes_df[~attributes_df['CatAttribId'].isin(existing_attributes['CatAttribId'])]
    else:
        new_attributes = attributes_df

    combined_attributes = pd.concat([existing_attributes, new_attributes], ignore_index=True)

    with pd.ExcelWriter(excel_path, engine='openpyxl') as writer:
        combined_products.to_excel(writer, sheet_name='products', index=False)
        combined_attributes.to_excel(writer, sheet_name='attributes', index=False)


def get_data_and_attributes(url, excel_path):
    products_df = get_data_per_product(url)
    attributes_df = get_category_attributes(url)
    append_to_excel(products_df, attributes_df, excel_path)


# Example: loop through categories and append to Excel
categories = [
    ('tire', tire_catagory_url),
    ('battery', battery_catagory_url),
    ('motor_oil', motor_oil_catagory_url),
]

for cat_name, url in categories:
    print(f"Processing {cat_name} ...")
    get_data_and_attributes(url, excel_file)

print("Done.")
