import pandas as pd
from bs4 import BeautifulSoup as bs
import json
import requests as req

def extract_ld_json(html_string):
    soup = bs(html_string, 'html.parser')
    
    # Find the first script tag with type="application/ld+json"
    script_tag = soup.find('script', {'type': 'application/ld+json'})
    
    if script_tag:
        try:
            return json.loads(script_tag.string)
        except json.JSONDecodeError:
            return None
    
    return None

def extract_all_data(html_string):
    data = extract_ld_json(html_string)
    
    if not data:
        return None
    
    # Extract all available fields
    extracted = {
        'name': data.get('name'),
        'description': data.get('description'),
        'telephone': data.get('telephone'),
        'url': data.get('url'),
        'logo': data.get('logo'),
        'identifier': data.get('identifier'),
        'address': data.get('address', {}),
        'opening_hours': data.get('openingHoursSpecification', []),
        'aggregate_rating': data.get('aggregateRating', {}),
        'reviews': data.get('review', []),
        'images': data.get('image', []),
        'social_links': data.get('sameAs', []),
        'potential_action': data.get('potentialAction', {}),
        'business_type': data.get('@type'),
        'context': data.get('@context'),
        'business_id': data.get('@id')
    }
    
    # Extract address components - streetAddress only
    address = extracted['address']
    extracted['street_address'] = address.get('streetAddress')
    extracted['address_region'] = address.get('addressRegion')
    extracted['address_country'] = address.get('addressCountry')
    extracted['address_locality'] = address.get('addressLocality')
    
    # Extract latitude and longitude as separate columns
    geo = data.get('geo', {})
    extracted['latitude'] = geo.get('latitude')
    extracted['longitude'] = geo.get('longitude')
    
    # Extract rating information
    rating = extracted['aggregate_rating']
    extracted['rating_value'] = rating.get('ratingValue')
    extracted['rating_count'] = rating.get('ratingCount')
    extracted['worst_rating'] = rating.get('worstRating')
    extracted['best_rating'] = rating.get('bestRating')
    
    # Extract opening hours in a more readable format
    opening_hours = []
    for hour in extracted['opening_hours']:
        opening_hours.append({
            'day': hour.get('dayOfWeek'),
            'open': hour.get('opens'),
            'close': hour.get('closes')
        })
    extracted['opening_hours_formatted'] = opening_hours
    
    # Extract first review if exists
    reviews = extracted['reviews']
    if reviews:
        first_review = reviews[0]
        extracted['first_review_author'] = first_review.get('author')
        extracted['first_review_body'] = first_review.get('reviewBody')
        extracted['first_review_date'] = first_review.get('datePublished')
        extracted['first_review_rating'] = first_review.get('reviewRating', {}).get('ratingValue')
    
    return extracted

# Main execution
response = req.get('https://behtarino.com/p/zrqbxsducx~%D8%AA%D8%B9%D9%85%DB%8C%D8%B1%DA%AF%D8%A7%D9%87-%D8%AA%D8%AE%D8%B5%D8%B5%DB%8C-%D8%B1%D9%86%D9%88-%D8%B2%D8%A6%D9%88%D8%B3')

if response.status_code == 200:
    all_data = extract_all_data(response.text)
    # Convert to DataFrame for easier handling
    df = pd.DataFrame([all_data])
    print("\n=== DataFrame ===")
    print(df.head())
    
    # Save to CSV if needed
    df.to_csv('behtarino_business_data.csv', index=False, encoding='utf-8')
    
else:
    print('Failed to fetch the page. Status code:', response.status_code)
