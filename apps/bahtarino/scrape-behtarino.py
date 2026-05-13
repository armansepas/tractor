# from pdp import scrape_behtarino_business_data , scrape_behtarino_to_csv
# import pandas as pd
# import json
# import time

# def process_json_file(file_path):
#     with open(file_path, 'r', encoding='utf-8') as file:
#         data = json.load(file)
    
#     for city, categories in data.items():
#         if isinstance(categories, dict):
#             for category, urls in categories.items():
#                 if isinstance(urls, list):
#                     for url in urls:
#                         if isinstance(url, str) and url.startswith('https://'):
#                             time.sleep(50)
#                             print(city,' ' ,category ,' ', url )
#                             scrape_behtarino_to_csv(url, city, category, 'my_business_data.csv')

# process_json_file('behtarino_data.json')


from pdp import scrape_behtarino_business_data, scrape_behtarino_to_csv
import pandas as pd
import json
import time
import os

def process_json_file(file_path):
    """
    Process JSON file containing Behtarino business data URLs
    """
    try:
        # Check if file exists
        if not os.path.exists(file_path):
            print(f"Error: File {file_path} not found!")
            return
        
        with open(file_path, 'r', encoding='utf-8') as file:
            data = json.load(file)
        
        print(f"Successfully loaded JSON data from {file_path}")
        print(f"Total cities found: {len(data)}")
        
        processed_count = 0
        error_count = 0
        
        for city, categories in data.items():
            if isinstance(categories, dict):
                print(f"\nProcessing city: {city}")
                print(f"Categories found: {len(categories)}")
                
                for category, urls in categories.items():
                    if isinstance(urls, list):
                        print(f"  Processing category: {category} (found {len(urls)} URLs)")
                        
                        for url in urls:
                            if isinstance(url, str) and url.startswith('https://'):
                                try:
                                    print(f"  Processing URL: {url}")
                                    
                                    # Add delay between requests
                                    time.sleep(0.3) 
                                    
                                    # Scrape data
                                    scrape_behtarino_to_csv(url, city, category, 'my_business_data.csv')
                                    processed_count += 1
                                    
                                    print(f"  ✓ Successfully processed: {url}")
                                    
                                except Exception as e:
                                    error_count += 1
                                    print(f"  ✗ Error processing {url}: {str(e)}")
                                    continue
                            else:
                                print(f"  Skipping invalid URL: {url}")
                    else:
                        print(f"  Warning: Expected list for category '{category}', got {type(urls)}")
            else:
                print(f"Warning: Expected dict for city '{city}', got {type(categories)}")
        
        print(f"\n=== Processing Summary ===")
        print(f"Successfully processed: {processed_count} URLs")
        print(f"Errors encountered: {error_count} URLs")
        
    except json.JSONDecodeError as e:
        print(f"JSON parsing error: {str(e)}")
    except Exception as e:
        print(f"Unexpected error: {str(e)}")

# Example usage:
if __name__ == "__main__":
    process_json_file('behtarino_data.json')
