import pandas as pd
from bs4 import BeautifulSoup
import requests
import json

def scrape_behtarino_business_data(url , city , category):
    """
    Scrape business data from a Behtarino business page
    
    Args:
        url (str): The URL of the Behtarino business page
        
    Returns:
        dict: Dictionary containing extracted business data, or None if failed
    """
    
    try:
        # Fetch the webpage
        response = requests.get(url)
        response.raise_for_status()  # Raise an exception for bad status codes
        
        # Parse HTML content
        soup = BeautifulSoup(response.content, 'html.parser')
        
        # Find the JSON-LD script tag containing business data
        script_tag = soup.find('script', {'type': 'application/ld+json'})
        
        if not script_tag:
            print("No JSON-LD script found")
            return None
            
        # Parse JSON data
        json_data = json.loads(script_tag.string)
        
        telephone = json_data.get('telephone')

        # Extract relevant information
        business_data = {

            'city': city,
            'category': category,
            'name': json_data.get('name'),
            'description': json_data.get('description'),
            'telephone': str(telephone) if telephone is not None else None,
            'url': json_data.get('url'),
            'images': json_data.get('image', []),
            'identifier': json_data.get('identifier'),
            'street_address': json_data.get('address', {}).get('streetAddress'),
            'latitude': json_data.get('geo', {}).get('latitude'),
            'longitude': json_data.get('geo', {}).get('longitude'),
            'social_links': json_data.get('sameAs', []),
            'logo': json_data.get('logo'),
            'address_region': json_data.get('address', {}).get('addressRegion'),
            'address_country': json_data.get('address', {}).get('addressCountry'),
            'address_locality': json_data.get('address', {}).get('addressLocality'),
            'rating_value': json_data.get('aggregateRating', {}).get('ratingValue'),
            'rating_count': json_data.get('aggregateRating', {}).get('reviewCount'),
            'worst_rating': json_data.get('aggregateRating', {}).get('worstRating'),
            'best_rating': json_data.get('aggregateRating', {}).get('bestRating'),
            'business_type': json_data.get('@type'),
            'context': json_data.get('@context'),
            'business_id': json_data.get('@id')
        }
        
        return business_data
        
    except requests.RequestException as e:
        print(f"Error fetching the URL: {e}")
        return None
    except json.JSONDecodeError as e:
        print(f"Error parsing JSON: {e}")
        return None
    except Exception as e:
        print(f"Unexpected error: {e}")
        return None

def scrape_behtarino_to_csv(url, city , category ,filename='behtarino_business_data.csv'):
    """
    Scrape business data from a Behtarino business page and save to CSV
    
    Args:
        url (str): The URL of the Behtarino business page
        filename (str): Output CSV filename
        
    Returns:
        bool: True if successful, False otherwise
    """
    
    data = scrape_behtarino_business_data(url, city , category)
    
    if data:
        df = pd.DataFrame([data])
        
        # Check if file exists to determine whether to write header
        import os
        file_exists = os.path.isfile(filename)

        df.to_csv(filename, mode='a', index=False, encoding='utf-8', header=not file_exists)
        print(f"Data successfully appended to {filename}")
        return True
    else:
        print("Failed to scrape data")
        return False

# Example usage:
if __name__ == "__main__":
    # Example URL (replace with actual Behtarino business URL)
    business_url = "https://behtarino.com/p/oqfeczzgmj~%D8%AA%D8%B9%D9%85%DB%8C%DB%8C%D8%B1%D8%A7%D8%AA-%DA%AF%DB%8C%D8%B1%D8%A8%DA%A9%D8%B3%D8%AF%DB%8C%D9%81%D8%B1%D8%A7%D9%86%D8%B3%DB%8C%D9%84-%D8%B9%D9%84%DB%8C-%D9%86%D8%B8%D8%B1"
    
    # # Method 1: Get data as dictionary
    # business_data = scrape_behtarino_business_data(business_url)
    # if business_data:
    #     print("Business Data:")
    #     for key, value in business_data.items():
    #         print(f"{key}: {value}")
    
    # Method 2: Save directly to CSV
    scrape_behtarino_to_csv(business_url, 'my_business_data.csv')
